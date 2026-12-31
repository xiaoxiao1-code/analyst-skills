# Meta 公开财报展示案例（2021A-2026E）

这 4 张图全部基于 Meta Platforms, Inc. 公开披露数据生成，用来演示 `business-charts` 在战略研究与行业汇报里的四种高级版式。

- `01_meta_ad_revenue_2021_2026E.png`：实绩与指引虚线堆积柱 + 顶部同比折线 + 应用日活胶囊行
- `02_meta_volume_price_quarterly.png`：15 个季度量价双轴 + 三阶段浅色分区背景
- `03_meta_region_and_margin.png`：分区域营收（右贴 CAGR）+ 经营利润率 + 核心产品年化规模卡片
- `04_meta_product_matrix_slide.png`：七条广告产品线的咨询风四列演进矩阵单页

## 数据来源

- **年度与季度广告收入、展示量与单价同比、分区域营收、经营利润率、应用家族日活（DAP）**：均取自 Meta SEC Form 10-K（2021–2025）与 Form 10-Q（2026Q1–Q3）
- **2026E 全年估算**：26Q1–Q3 实际广告收入 177.5 亿美元，加上 26Q4 官方总营收指引中值（745 亿美元）按 26Q3 广告占比 97.6% 折算
- **产品商业化年化规模与演进**：取自 Meta 2024–2026 官方业绩会与公开产品文档

## 本地重画

在仓库根目录执行（需安装 `requirements.txt` 及中文字体，优先思源黑体）：

```sh
python3 examples/meta/meta_charts.py
python3 examples/meta/meta_product_slide.py
```

系统未安装思源黑体时，可在命令后加 `--font-dir 字体目录`，或加 `--out 输出目录` 另存新副本。
