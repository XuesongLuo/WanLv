# wanlv.sql 数据筛选说明

源文件：`C:\Users\luoxu\Downloads\wanlv.sql`  
备份时间：2026-06-02  
分析结果：19 张表、837 条 `INSERT` 数据记录，同时包含 19 组删表和建表语句。

## 保留结果

精简文件为 `app/db/seeds/wanlv_curated_data.sql`，只包含 50 条可复用的
`INSERT`，不包含任何 DDL。

| 表 | 原记录数 | 保留数 | 保留内容 |
| --- | ---: | ---: | --- |
| `scenic_area` | 5 | 2 | 东湖植物园、灵山胜境 |
| `scenic_spot` | 31 | 21 | 两个真实景区的景点和出入口 |
| `scenic_geo_feature` | 15 | 7 | 两个真实景区的道路网络 |
| `tour_route` | 9 | 2 | 两个真实景区的官方路线 |
| `tour_route_geo` | 8 | 2 | 上述官方路线的轨迹 |
| `tour_route_spot` | 33 | 15 | 上述路线与景点的顺序关系 |
| `spot_reservation_rule` | 6 | 1 | 灵山胜境九龙灌浴的有效规则 |

筛选时还清除了两个景区记录中的占位联系电话，将灵山胜境错误的“苏州”地区和
地址修正为“滨湖区 / 无锡市滨湖区马山镇”，并统一了开放时间格式。

## 排除结果

以下内容不适合进入新的部署环境，因此全部排除：

| 表或内容 | 原记录数 | 排除原因 |
| --- | ---: | --- |
| `agent_route_geo` | 1 | 用户生成的历史路线 |
| `knowledge_document` | 2 | 只有旧文件元数据，状态为草稿且不含正文 |
| `map_interaction_log` | 19 | 测试和运行日志 |
| `message_store` | 13 | 旧 Agent 对话历史 |
| `spot_reservation_order` | 19 | 历史订单 |
| `spot_reservation_slot` | 77 | 日期均已过期 |
| `spot_reservation_visitor` | 15 | 游客隐私和历史预约数据 |
| `sys_admin_user` | 3 | 旧账号和密码数据 |
| `sys_normal_user` | 6 | 旧账号、手机号等个人数据 |
| `user_digital_profile` | 4 | 用户画像 |
| `visitor_message` | 546 | 游客聊天记录 |
| `visitor_session` | 25 | 游客会话和分析结果 |
| 测试景区及其关联配置 | 57 | 测试景区、景点、道路、路线和预约规则 |
| 所有 DDL | — | 表结构由 `python-back` 的安全初始化流程负责 |

不导入管理员账号。新环境如需管理员，可以在前端管理员登录页使用“初始化超级
管理员”功能创建，避免把旧备份中的密码记录带到新电脑。

## 导入行为

执行：

```powershell
python -m app.db.seed_import
```

导入器只接受允许列表中的 `INSERT INTO`，会转换为 `INSERT IGNORE` 并在单个
事务中执行。重复运行会跳过已存在的主键记录，不覆盖现有修改；任一语句失败时
会回滚本次导入。

如以后需要用同类备份重新生成精简文件，可从项目根目录执行：

```powershell
python scripts\build-curated-seed.py "C:\path\to\wanlv.sql"
```
