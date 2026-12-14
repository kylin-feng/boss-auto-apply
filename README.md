# boss-auto-apply

BOSS 直聘（zhipin.com）自动投递工具。在已登录的搜索页里读取岗位卡数据，直接调用站内打招呼接口完成批量投递，不打开岗位详情页、不做逐页点击。

核心思路：搜索结果页的岗位卡片是 Vue 组件，组件数据里已经带了打招呼接口需要的全部参数（securityId / encryptJobId / lid），所以不需要渲染详情页。

## 特性

- 搜索页直投：不打开岗位页，单批 15-20 家约 60-90 秒
- 多标签并行：同时开 4 个关键词页面并行投递，吞吐约 3 倍
- 过滤规则可配：薪资下限、公司白名单/黑名单、岗位名关键词、已投排重
- 动态排除：历史投递记录 + 当日已投，自动生成"公司+岗位"排重表
- 经验段筛选：支持 BOSS 的 experience 参数，翻新搜索结果池
- 限额保护：接口返回上限/风控文案时立即停止
- 结果持久化：批次结果写 localStorage + JSONL，避免页面刷新丢失

## 工作原理

```
搜索页 URL (query + city + experience)
   ↓
document.querySelectorAll('.job-card-wrap')  →  el.__vue__.data
   ↓
过滤：岗位名 / 薪资 / 公司名单 / 排重表
   ↓
POST /wapi/zpgeek/friend/add.json?securityId=&jobId=&lid=
   ↓
结果写入 window.__wapi.ok / fail / skip
```

`friend/add.json` 与岗位页"立即沟通"按钮是同一个底层接口，参数齐全即可直接调用。

## 快速开始

### 1. 环境要求

- Node.js 18+（脚本生成器用 Python 3.8+）
- 一个已登录 BOSS 直聘的浏览器会话
- 任意可注入页面脚本的方式：油猴脚本 / 浏览器控制台 / Puppeteer / Playwright

### 2. 生成注入脚本

```bash
python -X utf8 src/gen_script.py --config config.json --out dist/greet.js
```

生成器会读取 `config.json` 的过滤规则和 `data/applied.jsonl` 的历史投递记录，把排重表内联进脚本。

### 3. 注入执行

在 BOSS 搜索结果页注入 `dist/greet.js`，脚本立即返回 `kicked`，异步循环在页面内跑：

```js
// 注入后轮询结果
JSON.stringify(window.__wapi)
// { i: 6, ok: [...], fail: [...], skip: 9, stop: false, total: 15, done: true }
```

多标签并行时，每个标签页跑一个关键词，轮询所有标签页收集结果即可。

### 4. 落盘

```bash
python -X utf8 src/record.py --date 2026-01-01 --batch-dir data/batches
```

把当日批次文件汇总去重，写入 `data/applied.jsonl`。

## 配置说明

`config.example.json`：

```json
{
  "city": "101210100",
  "cap_per_batch": 20,
  "interval_ms": [3500, 5500],
  "salary_min_k": 15,
  "require_keyword": ["产品"],
  "exclude_keywords": ["实习", "兼职", "顾问", "销售", "校招", "管培"],
  "company_whitelist": ["阿里", "腾讯", "字节"],
  "company_blacklist": [],
  "keywords": ["AI产品经理", "Agent 产品经理", "大模型 产品经理"]
}
```

- `salary_min_k`：薪资上限低于该值的岗位跳过
- `company_whitelist`：非空时只投名单内公司（按公司名包含匹配）
- `company_blacklist`：命中即跳过
- 排重表由 `data/applied.jsonl` 自动生成，按"公司名 + 岗位名前 6 字"双匹配，避免把同公司不同岗位误判为重复

## 目录结构

```
├── src/
│   ├── gen_script.py     # 生成注入脚本（过滤规则 + 排重表内联）
│   ├── record.py         # 批次结果汇总落盘
│   └── greet.template.js # 注入脚本模板
├── config.example.json
├── data/
│   ├── applied.jsonl     # 历史投递记录（排重源）
│   └── batches/          # 当日批次结果
└── dist/                 # 生成的注入脚本
```

## 注意事项

- 本工具只做"打招呼"这一动作，不自动回复 HR 消息，不代答任何问题
- 平台对单日沟通数量有上限，脚本遇到上限文案会立即停止，请自行控制日投量
- 高频投递可能触发风控（搜索降权、验证码），建议单日不超过平台上限的 80%
- 投递效果取决于简历与岗位匹配度，批量投递不能替代针对性投递
- 使用者需自行遵守平台服务条款

## License

MIT
