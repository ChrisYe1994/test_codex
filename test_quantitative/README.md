# 市场事件情报系统（MVP）

用于交易辅助的事件筛选系统，核心流程：

- 多源抓取（RSS/Atom）
- 事件打分（关键词 + 信源权重 + 时效）
- SQLite 去重入库
- 高分事件告警

## 运行方式

单次抓取并处理：

```bash
python -m src.main --config config/config.example.json --db data/events.db
```

持续轮询：

```bash
python -m src.main --config config/config.example.json --db data/events.db --daemon
```

## 如何查看结果

1. 运行程序后，终端会直接打印中文告警（达到阈值才打印）。
2. 所有事件都会写入 `data/events.db`。
3. 查看数据库里的最新事件（中文字段）：

```bash
python -m src.main --db data/events.db --show-latest 20
```

## 输出语言说明

- 程序的告警文本、运行日志、查看命令输出，已改为中文。
- 新闻标题来自原始信源，通常是英文原文（不做自动翻译，避免误译影响交易判断）。

## 关键配置

配置文件：`config/config.example.json`

- `sources`: 信源列表
- `asset_keywords`: 资产关键词映射
- `impact_keywords`: 事件关键词及分值
- `alert_score_threshold`: 告警阈值
- `http`: 网络请求配置（超时、重试、退避、User-Agent、请求头）
- `webhook`: 外部告警配置
