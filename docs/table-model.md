# 表模型设计

## orders
| 字段 | 类型 | 说明 | 约束 |
|---|---|---|---|
| id | INTEGER | 主键 | PK, 自增 |
| order_no | VARCHAR(64) | 订单号 | UNIQUE, NOT NULL |
| sender_name | VARCHAR(128) | 发件人 | NOT NULL |
| receiver_name | VARCHAR(128) | 收件人 | NOT NULL |
| created_at | DATETIME | 创建时间 | NOT NULL |

## tracking_events
| 字段 | 类型 | 说明 | 约束 |
|---|---|---|---|
| id | INTEGER | 主键 | PK, 自增 |
| order_id | INTEGER | 所属订单 | FK -> orders.id, NOT NULL |
| stage | ENUM | 物流环节 | NOT NULL, INDEX |
| location | VARCHAR(128) | 当前站点 | NOT NULL |
| operator | VARCHAR(128) | 操作人 | NOT NULL |
| note | VARCHAR(512) | 备注 | 可空（默认空字符串） |
| event_time | DATETIME | 事件时间 | NOT NULL, INDEX |

## 索引建议
- `orders.order_no`
- `tracking_events.order_id`
- `tracking_events.stage`
- `tracking_events.event_time`

## ER 关系
- 一个订单（orders）对应多个物流事件（tracking_events）。
- 关系：`orders 1 --- N tracking_events`
