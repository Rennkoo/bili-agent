# 视频检索实验：多少个重合词项才够？

[实验脚本](compare_gates.py) · [回归测试](test_compare_gates.py) · [合成题集](cases.tsv) · [原始评测](README.md)

**结论**　保留当前默认策略。门槛从当前规则提高到两个重合词项，少了 4 次无答案误召回，同时损失 6 次首位命中。从两个提高到三个，又损失 2 次首位命中，误召回没有继续下降。

## 本地复跑

安装仓库依赖后，从仓库根目录执行。无需视频下载、API Key 或联网推理。

```bash
python tools/retrieval_eval/compare_gates.py
python tools/retrieval_eval/compare_gates.py --json gate-errors.json
python -m unittest discover -s tools/retrieval_eval -p "test_compare_gates.py"
```

JSON 输出仅新建文件。若已存在，请换用新文件名。每组的 `errors` 保留问题、预期字幕与实际首位字幕。预期值为空代表没有答案，实际值为空代表没有返回片段。

| 策略 | 有答案首位命中 ↑ | 无答案仍返回 ↓ | 错题总数 |
| --- | ---: | ---: | ---: |
| legacy · 旧排序 | 21 / 24 | 8 / 8 | 11 |
| current · 当前默认 | 21 / 24 | 5 / 8 | 8 |
| min2 · 至少两个重合词项 | 15 / 24 | 1 / 8 | 10 |
| min3 · 至少三个重合词项 | 13 / 24 | 1 / 8 | 12 |

## 如何解读差异

提问“显示器刷新率多少赫兹”时，关于显示器背后理线的字幕与问题共享词项，却没有给出刷新率。可在 JSON 中搜索该问题，比较各组实际返回。中文相邻的二、三字片段存在重叠，多个匹配词项可能都来自同一个词。

旧排序复用 [run.py](run.py) 的历史实现，当前组调用 [search_evidence](../../src/bili_agent/retrieval.py)，更严格的两组先按词项交集过滤，再调用同一检索器。脚本不改线上逻辑。样本固定且规模小，统计仅代表这 32 题，不能据此推断生成质量或真实流量效果。

下一轮可把同义改写、同主体不同属性、纯无关问题分开，并保留独立测试集。更换样本时先解释差异，再更新测试预期。
