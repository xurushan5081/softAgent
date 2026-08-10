# SOFTAGENT: AI 软件工程案例 - 物流跟踪系统

本工程演示一个完整 AI 软件工程案例，从业务规则到代码与测试落地，场景为物流订单跟踪：

`揽件 -> 交分拨 -> 干线运输 -> 末端派送 -> 签收`

## 强制变更流程（文档先行）

1. 先改文档（必须）
- 业务规则改动：先改 `docs/business-rules.md`
- 功能需求改动：先改 `docs/requirements.md`
- 数据字段改动：先改 `docs/table-model.md`

2. 文档确认后再开发（必须）
- 仅在文档已更新且确认后，才允许修改程序代码。
- 若用户直接要求改代码，先提醒并引导其先完成文档修改。

3. 开发后必须回填验证（必须）
- 补充或更新测试用例。
- 执行测试并记录结果。
- 若实现与文档不一致，以文档为准进行修正。

4. 对话执行约束（必须）
- 本项目默认遵循“先文档、后代码、再测试”的顺序。
- 未完成第 1 步前，不进入代码修改阶段。

## 1. 项目结构

```text
SOFTAGENT/
  app/
    database.py
    models.py
    schemas.py
    services.py
    main.py
    static/prototype.html
  docs/
    business-rules.md
    requirements.md
    table-model.md
  tests/
    test_api.py
  requirements.txt
  README.md
```

## 2. 覆盖能力

- 业务规则：见 `docs/business-rules.md`
- 需求文档（PRD 简版）：见 `docs/requirements.md`
- 表模型设计：见 `docs/table-model.md`
- API：订单创建、事件追加、进度查询、订单轨迹查询
- 原型：`/prototype` 页面为韵达物流跟踪风格，支持按运单号查询轨迹与示例运单点击填充
- 示例数据：系统启动时自动补齐 5 个示例订单，每单包含揽交运派签全链路轨迹
- 自动化测试：`pytest` 覆盖主路径和规则校验

## 3. 运单号查询与示例数据

- 查询方式：在原型页输入运单号后查询，或点击示例运单号标签。
- 示例运单号：
  - `YD20260803001` 构造5个完整节点
  - `YD20260803002` 构造5个完整节点
  - `YD20260803003` 构造3个节点
  - `YD20260803004` 构造2个节点
  - `YD20260803005` 构造1个节点
- 每个示例运单处于这五个节点归集：
  - 揽件（pickup）
  - 交分拨（hub_transfer）
  - 干线运输（linehaul）
  - 末端派送（last_mile）
  - 签收（signed）
- 示例接口：`GET /sample-orders`，返回当前可用示例运单号。

## 底部广告栏示例数据，只显示图片和名称，不要显示其他文字，点击跳转地址即可
  - 第一个广告栏 地址：韵达官网，图片：快递寄件
  - 第二个广告栏 地址：京东官网，图片：京东商城
  - 第三个广告栏 地址：淘宝官网，图片：淘宝商城

## 4. 启动方式

```bash
cd SOFTAGENT
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8010
```

打开以下地址：
- API 文档：http://127.0.0.1:8010/docs
- 原型页面：http://127.0.0.1:8010/prototype

## 5. API 示例

### 创建订单

```http
POST /orders
Content-Type: application/json

{
  "order_no": "SO-20260803-001",
  "sender_name": "上海仓A",
  "receiver_name": "广州门店B"
}
```

### 新增事件

```http
POST /orders/{order_id}/events
Content-Type: application/json

{
  "stage": "pickup",
  "location": "上海仓",
  "operator": "张三",
  "note": "揽件完成",
  "event_time": "2026-08-03T09:30:00"
}
```

### 查询进度

```http
GET /orders/{order_id}/progress
```

### 按运单号查询轨迹

```http
GET /orders/by-no/{order_no}
```

### 查询示例运单号

```http
GET /sample-orders
```

## 6. 运行测试

```bash
cd SOFTAGENT
pytest -q
```
