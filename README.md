# json-flatten

把嵌套 JSON / JSONL 压平成一张 CSV：对象键用 `.` 连接，数组下标写成 `[0]`，可以直接丢进 Excel 或 `csv-checkup`。

零依赖，标准库。

## 它解决什么

接口日志、埋点事件、Mongo 导出、飞书 webhook 记录，都是「一层套一层」的 JSON：

```json
{"id": 7, "user": {"name": "张三", "tags": ["vip", "beta"]}, "items": [{"sku": "A1", "qty": 2}]}
```

要统计「哪个 sku 卖得多」，先得像 `jq` 一样把结构摊开。`jq` 很强，但记不住语法；`pandas.json_normalize` 要装环境。这个脚本只有一条命令：

```csv
id,user.name,user.tags[0],user.tags[1],items[0].sku,items[0].qty
7,张三,vip,beta,A1,2
```

## 特性

- **数组下标成列名**：`items[0].sku`、`items[1].sku` 各占一列，扁平且可排序。
- **JSONL 自动识别**：`.jsonl` / `.ndjson` 后缀自动按行解析，也可 `--jsonl` 强制。
- **列取并集**：不同记录字段不完全一致时，Header 是所有出现过键的并集，缺的留空。
- **空对象 / 空数组不丢**：`{"meta": {}}` 会保留一列 `meta`（空值），而不是整列消失。
- **stdin / stdout 友好**：既能当管道过滤器，也能 `-o` 落地。
- **UTF-8 BOM 输出**：`-o` 写文件时带 BOM，Excel 双击不乱码。

## 用法

```bash
# 单个 JSON 文件
python json_flatten.py api.json -o api.csv

# 事件流（每行一个对象）
python json_flatten.py events.jsonl --tsv > events.tsv

# 管道
cat data.json | python json_flatten.py --sep / > data.csv

# 不要表头，方便追加到已有文件
python json_flatten.py part2.json --no-header >> all.csv
```

## 参数

| 参数 | 说明 |
| --- | --- |
| `path` | 输入文件，省略则读 stdin |
| `-o FILE` | 输出文件，省略则打到 stdout |
| `--tsv` | Tab 分隔 |
| `--jsonl` | 强制按 JSON Lines 解析 |
| `--sep STR` | 键连接符，默认 `.` |
| `--no-header` | 不输出表头 |

## 边界与取舍

- **数组是「按位置展开」**：第 0 个元素进 `[0]` 列。元素顺序不固定时（比如商品列表乱序），这种展开会错位——那种场景应该先把数组拍平成多行，不在本工具范围。
- **深层嵌套不会截断**：`a.b.c.d.e` 都会成为列名，列数可能很多，建议配合 `--sep` 换短分隔符。
- **不做类型推断**：所有值按字符串写出，数值统计交给 `csv-checkup` 或 Excel。
- **超大 JSON 全量读入内存**：GB 级文件请改用流式解析（ijson）。

## License

MIT
