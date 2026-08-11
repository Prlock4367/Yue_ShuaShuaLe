"""
挂刀比例计算器 — 核心算法

核心概念：
    挂刀比例 = 第三方平台价格 / Steam 实际到手价
    比例越低，折扣越大，越划算

Steam 手续费：
    Steam 抽成 5% + 发行商抽成 10% = 总抽成 15%（最少各 1 元）
    例：买家支付 100 元，卖家实际到手 85 元

计算口径：
    - 最优买入折扣：三方平台最低挂售价 / Steam 最优求购到手价
    - 最优卖出折扣：三方平台最低挂售价 / Steam 最低在售到手价
    - 综合折扣：最优买入 × 0.6 + 最优卖出 × 0.4
"""

import logging
from math import floor
from typing import Union, Optional

logger = logging.getLogger("yue.calculator")

# Steam 手续费参数（中国区 Steam，2025-12 调整后，与官方口径一致）
STEAM_FEE_RATE = 0.05      # Steam 平台抽成
PUBLISHER_FEE_RATE = 0.10  # 发行商抽成
MIN_FEE_CENTS = 7          # 每档手续费最低保底：$0.01 ≈ ¥0.07

# 支持的平台列表（2026-08-04：只启用悠悠）
PLATFORMS = ["uuyp"]


# ============================================================
# Steam 手续费计算
# ============================================================

def _fee_helper(received_amount: int) -> dict:
    """手续费辅助计算

    参数:
        received_amount: 卖家预计到手金额（分）

    返回:
        {"steam_fee": int, "publisher_fee": int, "fees": int, "amount": int}
    """
    steam_fee = floor(max(received_amount * STEAM_FEE_RATE, MIN_FEE_CENTS))
    publisher_fee = floor(max(received_amount * PUBLISHER_FEE_RATE, MIN_FEE_CENTS))
    fees = steam_fee + publisher_fee
    return {
        "steam_fee": steam_fee,
        "publisher_fee": publisher_fee,
        "fees": fees,
        "amount": received_amount + fees,
    }


def calculate_after_fee(amount: Union[float, int, str]) -> float:
    """计算 Steam 卖家实际到手金额

    已知买家支付总额（商品标价），反推卖家实际到手金额。
    Steam 手续费为阶梯式：Steam 抽成 5% + 发行商抽成 10%，最低各 1 元。

    参数:
        amount: 买家支付总额（Steam 标价，元）

    返回:
        卖家实际到手金额（元）
    """
    if isinstance(amount, str):
        amount = round(float(amount))
    if not isinstance(amount, (int, float)):
        return 0.0
    if amount <= 0:
        return 0.0

    amount_cents = round(float(amount) * 100)
    if amount_cents <= 0:
        return 0.0

    # 迭代逼近：先估算到手金额
    estimated = floor(amount_cents / (STEAM_FEE_RATE + PUBLISHER_FEE_RATE + 1))
    ever_undershot = False
    fees = _fee_helper(estimated)

    iteration = 0
    while fees["amount"] != amount_cents and iteration < 10:
        if fees["amount"] > amount_cents:
            if ever_undershot:
                # 上次超了这次又超了 → 修正
                fees["steam_fee"] += amount_cents - fees["amount"]
                fees["amount"] = amount_cents
                break
            else:
                estimated -= 1
        else:
            ever_undershot = True
            estimated += 1
        fees = _fee_helper(estimated)
        iteration += 1

    return (amount_cents - fees["fees"]) / 100.0


def calculate_steam_buy_after_fee(buy_order_price: float) -> float:
    """计算 Steam 求购价的到手金额

    求购价 = 买家愿意支付的总价（已含手续费）
    直接调用 calculate_after_fee 即可

    参数:
        buy_order_price: Steam 求购单价

    返回:
        卖家实际到手金额
    """
    return calculate_after_fee(buy_order_price)


# ============================================================
# 比率计算
# ============================================================

def calculate_ratio(platform_price: float, steam_price: float) -> float:
    """计算挂刀比例

    平台价格 / Steam 到手价格
    例: platform_price=85, steam_price=100 → ratio=0.85 → 85折

    参数:
        platform_price: 第三方平台价格
        steam_price: Steam 到手价格

    返回:
        挂刀比例（小数，如 0.85 表示 85 折）
    """
    if steam_price <= 0:
        return 999.0
    return platform_price / steam_price


def weighted_ratio(buy_ratio: float, sell_ratio: float) -> float:
    """综合加权 = 买入 × 0.6 + 卖出 × 0.4（单点定义，scheduler 复用，勿双写）"""
    if buy_ratio < 100 and sell_ratio < 100:
        return round(buy_ratio * 0.6 + sell_ratio * 0.4, 4)
    if buy_ratio < 100:
        return buy_ratio
    if sell_ratio < 100:
        return sell_ratio
    return 999


# ============================================================
# 核心算法：计算所有比率
# ============================================================

def calculate_all_ratios(item_data: dict) -> dict:
    """计算一个饰品的所有比例指标

    参数:
        item_data: {
            "uuyp_orders": [[price, duration, rate], ...],
            "steam_volume": {"volume": int, "median_price": float, "lowest_price": float},
            "steam_orders": {"buy_orders": [[price, count], ...], "sell_orders": [[price, count], ...]},
            "reference_price": float,  # 悠悠参考价（低价/高价分支依据）
        }

    返回:
        {
            "prices": { platform -> {optimal_price, safe_price, ratio_buy, ratio_sell} },
            "steam": {optimal_buy_price, safe_buy_price, optimal_sell_price, volume_24h},
            "optimal_buy_ratio": float,
            "optimal_sell_ratio": float,
            "weighted_ratio": float,
        }
    """
    result = {
        "prices": {},
        "steam": {},
        "optimal_buy_ratio": 999.0,
        "optimal_sell_ratio": 999.0,
        "weighted_ratio": 999.0,
    }

    steam_orders = item_data.get("steam_orders", {})
    steam_volume = item_data.get("steam_volume", {})
    # 参考价：优先通用 reference_price（调度器传悠悠最低在售价），兼容旧 buff_reference_price
    buff_ref_price = (
        item_data.get("reference_price", 0)
        or item_data.get("buff_reference_price", 0)
        or 0
    )

    buy_orders = steam_orders.get("buy_orders", [])
    sell_orders = steam_orders.get("sell_orders", [])
    volume_24h = steam_volume.get("volume", 0)
    # 无 Steam 订单时无法算比例，但仍要解析平台价格供 UI 展示（比例保持 999）
    has_steam = bool(buy_orders or sell_orders)
    # 当前标的的平台：默认悠悠；TF2 曼恩钥匙走 BUFF（scheduler 传 item_data["platform"]）
    active_platforms = [item_data.get("platform") or "uuyp"]

    # ── Steam 到手价计算（仅当有订单数据）──
    optimal_buy_price = safe_buy_price = optimal_sell_price = 0.0
    if has_steam:
        # 最优求购到手价
        optimal_buy_price_raw = buy_orders[0][0] if buy_orders else 0
        optimal_buy_price = calculate_steam_buy_after_fee(optimal_buy_price_raw)

        # 安全求购（求购量 >= 3 的前缀）
        safe_buy_list = [p for p, c in buy_orders if int(c) >= 3]
        safe_buy_price_raw = safe_buy_list[0] if safe_buy_list else (buy_orders[-1][0] if buy_orders else 0)
        safe_buy_price = calculate_steam_buy_after_fee(safe_buy_price_raw)

        # 最优在售到手价（2026-08-11 改：取倒数第二低 sell_orders[1]，跳过最低——
        # 最低一档常是散户低价脏单，倒数第二低才是"正经量"价位。产品特色口径。）
        optimal_sell_price_raw = (
            sell_orders[1][0] if len(sell_orders) >= 2
            else (sell_orders[0][0] if sell_orders else 0)
        )
        optimal_sell_price = calculate_steam_buy_after_fee(optimal_sell_price_raw)

        result["steam"] = {
            "optimal_buy_price": round(optimal_buy_price, 2),
            "safe_buy_price": round(safe_buy_price, 2),
            "optimal_sell_price": round(optimal_sell_price, 2),
            "optimal_buy_price_raw": optimal_buy_price_raw,
            "optimal_sell_price_raw": optimal_sell_price_raw,
            "volume_24h": volume_24h,
        }

    # ── 各平台价格解析（始终计算，供 UI 展示）──
    platform_prices = {}

    for platform in active_platforms:
        orders = item_data.get(f"{platform}_orders", [])
        prices = {"optimal_price": 9999999, "safe_price": 9999999}

        if orders and len(orders) > 0:
            # 底价口径（2026-08-08 定）：optimal = 第 3 张单的价（跳过前 2 个散户异常单）。
            # 前 2 单常是散户低价挂 1 个（无参考意义，会带偏底价）；第 3 单起才是"正经量"价位。
            # 安全价：高价饰品取前三中发货最快那单；低价饰品同 optimal。
            _opt_idx = min(2, len(orders) - 1)  # 第 3 单（index 2），订单不足时取最后一单
            prices["optimal_price"] = orders[_opt_idx][0]
            if buff_ref_price > 8:
                # 高价饰品：安全价 = 前三中发货最快那单
                min_duration = 9999
                safe_idx = 0
                for i in range(min(3, len(orders))):
                    dur = orders[i][1] if orders[i][1] else 9999
                    if dur < min_duration:
                        min_duration = dur
                        safe_idx = i
                prices["safe_price"] = orders[safe_idx][0]
            else:
                # 低价饰品：安全价同底价（第 3 单即代表稳定可买价）
                prices["safe_price"] = prices["optimal_price"]
        else:
            prices["optimal_price"] = 9999999
            prices["safe_price"] = 9999999

        platform_prices[platform] = prices

    # ── 计算各平台比率（仅当有 Steam 基准）──
    # 比例口径（2026-08-09 定）：分子 = 平台参考价（不是底价 optimal）。
    #   悠悠参考价 = 搜索 Price / BUFF sell_reference_price（scheduler 传入 reference_price）。
    #   分母 = Steam 到手价（已扣手续费）。参考价缺失（≤0）时回退底价兜底。
    for platform, prices in platform_prices.items():
        opt_price = prices["optimal_price"]
        safe_price = prices["safe_price"]
        num = buff_ref_price if buff_ref_price > 0 else opt_price  # 参考价为准，缺则底价兜底

        ratio_buy_opt = calculate_ratio(num, optimal_buy_price) if has_steam else 999
        ratio_buy_safe = calculate_ratio(safe_price, safe_buy_price) if has_steam else 999
        ratio_sell_opt = calculate_ratio(num, optimal_sell_price) if has_steam else 999
        ratio_sell_safe = calculate_ratio(safe_price, optimal_sell_price) if has_steam else 999

        result["prices"][platform] = {
            "optimal_price": round(opt_price, 2) if opt_price < 9999999 else 0,
            "safe_price": round(safe_price, 2) if safe_price < 9999999 else 0,
            "ratio_buy": round(ratio_buy_opt, 4) if ratio_buy_opt < 100 else 999,
            "ratio_buy_safe": round(ratio_buy_safe, 4) if ratio_buy_safe < 100 else 999,
            "ratio_sell": round(ratio_sell_opt, 4) if ratio_sell_opt < 100 else 999,
            "ratio_sell_safe": round(ratio_sell_safe, 4) if ratio_sell_safe < 100 else 999,
        }

    # ── 综合最优比率（仅当有 Steam）──
    if has_steam:
        valid_buy = [
            result["prices"][p]["ratio_buy"]
            for p in active_platforms
            if result["prices"][p]["ratio_buy"] < 100
        ]
        valid_sell = [
            result["prices"][p]["ratio_sell"]
            for p in active_platforms
            if result["prices"][p]["ratio_sell"] < 100
        ]

        optimal_buy_ratio = min(valid_buy) if valid_buy else 999
        optimal_sell_ratio = min(valid_sell) if valid_sell else 999

        result["optimal_buy_ratio"] = round(optimal_buy_ratio, 4)
        result["optimal_sell_ratio"] = round(optimal_sell_ratio, 4)

        # 综合加权 = 买入 × 0.6 + 卖出 × 0.4（weighted_ratio 单点）
        result["weighted_ratio"] = weighted_ratio(optimal_buy_ratio, optimal_sell_ratio)

    return result
