<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/Flask-3-blue.svg" alt="Flask">
  <img src="https://img.shields.io/badge/SQLite-3-blue.svg" alt="SQLite">
  <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License">
  <img src="https://img.shields.io/github/v/release/Prlock4367/Yue_ShuaShuaLe?color=red&label=version" alt="Version">
</p>

<h1 align="center">
  💰 Yue_ShuaShuaLe
</h1>

<p align="center">
  <strong>Steam 余额刷刷乐 · 余额比例行情站</strong><br>
  实时追踪 BUFF / Steam / 悠悠（UUYP）三平台价格 · 数据每小时自动更新
</p>

<p align="center">
  <a href="https://yue.shuashuale.top">🌐 生产站点</a> ·
  <a href="https://github.com/Prlock4367/Yue_ShuaShuaLe/issues">🐛 反馈 Issues</a>
</p>

---

> 📖 **余额比例怎么算？** 比例 = 平台买入价 ÷ Steam 到手价（到手价 = 标价扣 15% 手续费）。比例越低越划算。

---

## 🛠️ 技术栈

| 技术 | 用途 |
|------|------|
| Python + Flask | Web 页面 + JSON API |
| SQLite | 三库分离（实时价格 / 价格走势 / 归档） |
| gunicorn | 生产部署 |

---

## 🔧 仓库说明

- Python 3.9+（本仓库为展示版：前端页面 + 挂刀比例算法，不含数据抓取逻辑）

---

## ❓ 常见问题

- **余额比例是什么？** 平台买入价 ÷ Steam 到手价（扣 15% 手续费后），比例越低越划算
- **为什么不用 ×0.87？** 那是口算近似；本站按 Steam 阶梯手续费（平台 5% + 游戏 10%，各最低 1 元）精确迭代，分毫不差
- **数据多久更新？** 实时价每小时自动更新，平台官方历史每日多次
- **挂单要等吗？** 平台买入的饰品挂单出售通常有 7 天冷静期（CS2 / DOTA2 适用），其他游戏（如 TF2）可实时交易

---

## 🧪 后续计划

- 🔄 悠悠求购价
- 🔄 更多跟踪标的

---

## 📞 反馈与交流

- **GitHub Issues**：[提交 Bug / 建议](https://github.com/Prlock4367/Yue_ShuaShuaLe/issues)

---

## 📄 许可证

本项目采用 **MIT License** 开源，详情见 [LICENSE](LICENSE) 文件。

---

## ⚠️ 免责声明

本站提供第三方平台与 Steam 市场的行情数据，数据自动采集、仅供参考，实际交易价格以各平台为准。
使用第三方平台与 Steam 请遵守各自平台规则；饰品价格存在波动风险，请合理使用。本站不构成任何投资或交易建议。

---

<p align="center">Made with ❤️ by Prlock</p>
