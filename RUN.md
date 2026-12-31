# 本地安装与运行指南

想先看成品效果，直接打开 [README.md](README.md)（含 Meta 公开财报 4 张成品图与写作去 AI 味对照）。经分决策练习案例在 `case/`，下载仓库后双击 [case/decision.html](case/decision.html) 可在浏览器里拖动假设试算，纯本地运行不发数据。

## 一、复画 Meta 公开财报四张图

绘图依赖 Matplotlib、NumPy 与 Pillow，需要本机中文字体（建议思源黑体常规、中等、粗体；未装到系统时在命令后加 `--font-dir 字体目录`）。字体不随项目分发。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 examples/meta/meta_charts.py
python3 examples/meta/meta_product_slide.py
```

默认输出 4 张 3,360 × 1,860 像素（300 DPI）PNG 到 `examples/meta/figures/`。完整口径与来源说明见 [examples/meta/README.md](examples/meta/README.md)。

## 二、让助手按规范做一份分析

两个文件夹都能单独使用。保留各自的 `SKILL.md`、`references` 和 `scripts` 放在一起。支持本地 Skill 的工具可以将相应文件夹放到其技能目录。也可以直接让助手读取其中的说明文件。

- [business-charts](skills/business-charts/SKILL.md) 用来核对数据、解释收入和费率的变化、选图及检查版面。
- [analysis-writing](skills/analysis-writing/SKILL.md) 用来核对草稿，保留数字、证据和个人语气，再按读者要做的决定调整顺序。

给助手一条具体任务。例如「我下周要决定是否调换首页位置。先读画图规范，按最近八周的两张表定位异常，画能决定下一步查什么的图。再按写作规范把建议写成一页。不要动原始文件。若还不能作决定，写出缺的证据。」

## 三、经分案例复算

以下操作从本项目根目录开始。使用 Python 3.10 或更高版本。算账和审稿只用标准库。输出文件和目录都使用新名字，重复运行时请改名。

```sh
python3 skills/business-charts/scripts/decompose.py case/business.csv case/totals.csv --weeks 5 8 --out split.csv
```

应该看到服务费收入从 800 万元增至 858 万元。成交规模变化多收 240 万元，成交占比变化少收 234 万元，组内费率变化多收 52 万元。逐项检查 `split.csv`，或对照[已生成的结果](case/calculation.csv)。

将 `--weeks 5 8` 改成 `--weeks 8 8`，去掉 `--out split.csv`，可以只看第 8 周，收入应减少 2.47 万元。两次范围有重叠，不要相加。

## 四、复画经分案例五张图

绘图使用 Matplotlib，需要系统有中文字体。建议使用思源黑体简体中文的常规、中等和粗体字重。没有安装到系统时，可在绘图命令末尾加 `--font-dir 字体所在目录`。字体不随项目分发。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 skills/business-charts/scripts/plot.py case/business.csv case/totals.csv --example --out figures
```

上面是 macOS 和 Linux 的写法。Windows 可直接使用 `.venv\Scripts\python.exe` 运行安装和绘图命令。仅需看图时，打开[案例](README.md)即可。

每张图为 2,240 × 1,240 像素。输出前检查标签是否重合、文字有无超出画布。字体不同会影响结果，还要检查文字与折线是否相碰、读者能否看清楚。

## 五、换成自己的数据

把两张表放在自己有权处理数据的本地目录，运行时替换两个文件路径。发布项目时不要包含这个目录。数据必须是同一批结算订单，两期周次一一对应。需要看同比时，基期必须是去年相应周。

[分业务明细](case/business.csv)每周每类一行。[对照总表](case/totals.csv)每周一行，用独立核实过的总数。CSV 使用 UTF-8 编码，第一行按下列顺序填写。

```text
week,category,gmv_base,fee_base,gmv_now,fee_now
week,gmv_base,fee_base,gmv_now,fee_now
```

| 字段 | 如何填写 |
| --- | --- |
| `week` | 连续的正整数。两年共用同一列周次。 |
| `category` | 互斥且完整的业务分类，不要同时放父项、子项或合计行。 |
| `gmv_base`、`gmv_now` | 去年、今年已结算成交额。 |
| `fee_base`、`fee_now` | 上述订单对应的两期服务费收入。 |

- 金额用非负十进制数字，不加千分位和单位，最多八位小数。基期和本期使用相同币种及单位。样例假定服务费不超过成交额。存在净退款、其他收入应先分开核对。
- 真正无成交的类别请在对应期填两个零。空白、缺周、重复、明细加不回总表都会报错。两年分类发生变化时，先按共同分类整理。系统无法辨别业务口径是否相同。
- 分解支持任意类别数及完整的连续周。绘图模板使用第 1 至 8 周，每周 7 天，金额单位固定为万元。图二至图四按三类业务的比较设计，要求后四周恰有三类业务，两期均有成交，各周基期收入大于零。若色块太窄、文字太长或类别增减，按[选图说明](skills/business-charts/references/gallery.md)改用合适的版式，保留复算结果。

换数据时去掉 `--example`。默认输出四张历史图。若想再比较两项业务，指定 `--swap`。在案例上换一个假设试试。

```sh
python3 skills/business-charts/scripts/plot.py case/business.csv case/totals.csv --swap 车票 酒店 100 30 20 --out alternate
```

这次车票在全平台少卖 100 万元，首页酒店多卖 30 万元，其中 20% 是原本会从别处成交的订单。酒店净增 24 万元成交，平台多收 6,000 元。最后一个参数是百分数，20 表示 20%。新业务沿用后四周的平均费率。未计成本、其他业务变化或用户未来复购。

## 六、审稿脚本

```sh
python3 skills/analysis-writing/scripts/review.py case/draft.md
python3 skills/analysis-writing/scripts/review.py case/draft.md case/brief.md --keep "第 8 周"
```

第一行查一份稿子。第二行比较两份文件，核对数字、单位、版本和限定词的增减。`--keep` 可以多次出现，要求原稿和新稿中都能找到这段原文。比如把保留项改成 `--keep "部分用户可能会从搜索改到首页下单"`，它会报告新稿没有原句。引语须人工回查。

脚本不连接大模型，不自动改文。语气是否合适、两句话是否互相支持、金额是否记到了另一项业务，都要回到原表和原句判断。全文计数一样也可能出错。修正练习稿中的错误数字会触发提示，合理改动可以保留。详见[逐句改稿](skills/analysis-writing/references/editing.md)。

普通提示返回 0。指定的保留项有缺失时返回 1。输入不合要求或读写失败时返回 2。

## 七、反算收入持平需要多少成交额

[附加练习](case/practice.md)解释为什么同样缺 2.47 万元服务费，交给不同团队时成交目标不能相同。

```sh
python3 skills/business-charts/scripts/breakeven.py case/business.csv case/totals.csv --example --out weekly.csv --plot threshold.png
```

去掉 `--plot threshold.png` 时只生成测算表，无需绘图库。输入格式和分解脚本完全相同。换成自己的数据时去掉 `--example`。收入已经超过去年时，需补金额为零。存在缺口但没有可用费率时，这一项留空。若要作图，使用八个完整周，两期均有收入，纵轴为同比 -10% 到 50% 范围以内的数据。

## 八、运行测试套件

```sh
python3 -m unittest discover -s tests -v
```

数值和文字测试不依赖绘图库。绘图测试需要 Matplotlib 和可用的中文字体。未安装时会显示跳过。
