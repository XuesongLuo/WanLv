SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- LangChain SQLChatMessageHistory 使用的完整消息表。
-- 这张表保留 LangChain 原生消息 JSON，不做清空、不做压缩，适合用于完整历史回放。
CREATE TABLE IF NOT EXISTS `agent_langchain_message` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `session_id` varchar(255) NOT NULL COMMENT 'LangChain 会话ID，对应后端传入的 session_id',
  `message` longtext NOT NULL COMMENT 'LangChain 序列化后的消息JSON',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_agent_langchain_message_session_id` (`session_id`),
  KEY `idx_agent_langchain_message_create_time` (`create_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='LangChain完整聊天记录表';

-- Agent 会话主表，用于保存业务会话元数据。
CREATE TABLE IF NOT EXISTS `agent_session` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `session_code` varchar(191) NOT NULL COMMENT '会话业务编码，供后端和客户端关联使用',
  `tenant_id` varchar(64) DEFAULT NULL COMMENT '租户ID，支持多项目隔离',
  `app_code` varchar(64) DEFAULT NULL COMMENT '应用编码，用于区分接入项目',
  `assistant_code` varchar(64) DEFAULT NULL COMMENT '助手编码，用于区分不同agent实例',
  `channel` varchar(32) DEFAULT NULL COMMENT '会话渠道，如APP/WEB/WECHAT/VOICE',
  `end_user_id` varchar(100) DEFAULT NULL COMMENT '终端用户标识，兼容非数值型用户ID',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `user_name` varchar(100) DEFAULT NULL COMMENT '用户账号或名称',
  `user_nickname` varchar(100) DEFAULT NULL COMMENT '用户昵称',
  `age` int DEFAULT NULL COMMENT '用户年龄',
  `gender` varchar(20) DEFAULT NULL COMMENT '用户性别',
  `report_date` date DEFAULT NULL COMMENT '会话归属日期',
  `source_type` varchar(32) DEFAULT NULL COMMENT '会话来源：GLOBAL_CHAT/SCENIC_DETAIL/ROUTE_DETAIL',
  `source_id` varchar(64) DEFAULT NULL COMMENT '上游业务对象ID',
  `session_type` varchar(32) NOT NULL DEFAULT 'CONSULTATION' COMMENT '会话类型：CONSULTATION/SCENIC_SERVICE',
  `session_status` varchar(32) NOT NULL DEFAULT 'ACTIVE' COMMENT '会话状态：ACTIVE/ARCHIVED/CLOSED',
  `scenic_area_id` bigint DEFAULT NULL COMMENT '已绑定的景区ID',
  `current_topic` varchar(100) DEFAULT NULL COMMENT '当前主话题，便于路由和摘要',
  `message_count` int NOT NULL DEFAULT 0 COMMENT '会话内消息总数',
  `latest_context_version` int NOT NULL DEFAULT 0 COMMENT '最新上下文压缩版本号',
  `last_message_at` datetime DEFAULT NULL COMMENT '最近一条消息时间',
  `archived_at` datetime DEFAULT NULL COMMENT '归档时间',
  `context_json` json DEFAULT NULL COMMENT '通用业务上下文，承载项目相关上下文信息',
  `metadata_json` json DEFAULT NULL COMMENT '通用元数据，承载技术或链路附加信息',
  `extra_json` json DEFAULT NULL COMMENT '预留的会话扩展信息',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_agent_session_code` (`session_code`),
  KEY `idx_agent_session_tenant_app` (`tenant_id`,`app_code`),
  KEY `idx_agent_session_user_id` (`user_id`),
  KEY `idx_agent_session_report_date` (`report_date`),
  KEY `idx_agent_session_status` (`session_status`),
  KEY `idx_agent_session_last_message_at` (`last_message_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Agent会话主表';

-- Agent 业务消息表，用于高效查询和前端展示；完整 LangChain 消息仍以 agent_langchain_message 为准。
CREATE TABLE IF NOT EXISTS `agent_message` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `session_id` bigint NOT NULL COMMENT '关联 agent_session.id',
  `session_code` varchar(191) NOT NULL COMMENT '会话业务编码，便于查询',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `message_no` int NOT NULL COMMENT '会话内消息顺序号',
  `role` varchar(20) NOT NULL COMMENT '消息角色：user/assistant/system/tool',
  `message_type` varchar(30) NOT NULL DEFAULT 'text' COMMENT '消息类型：text/voice/image/json/event',
  `content` longtext COMMENT '标准化后的文本内容',
  `raw_payload` json DEFAULT NULL COMMENT '原始请求或工具调用载荷',
  `tool_name` varchar(100) DEFAULT NULL COMMENT '当角色为 tool 时的工具名称',
  `tool_call_id` varchar(100) DEFAULT NULL COMMENT '模型运行时的工具调用ID',
  `token_count` int DEFAULT NULL COMMENT '可选的token数量',
  `latency_ms` int DEFAULT NULL COMMENT '可选的生成耗时',
  `is_visible_to_user` tinyint NOT NULL DEFAULT 1 COMMENT '是否对用户可见：1-可见，0-内部消息',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_agent_message_session_no` (`session_id`, `message_no`),
  KEY `idx_agent_message_session_id` (`session_id`),
  KEY `idx_agent_message_user_id` (`user_id`),
  KEY `idx_agent_message_role` (`role`),
  KEY `idx_agent_message_create_time` (`create_time`),
  CONSTRAINT `fk_agent_message_session` FOREIGN KEY (`session_id`) REFERENCES `agent_session` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Agent业务聊天记录表';

-- 给大模型续聊使用的上下文压缩快照。
-- 这张表只保存压缩记忆，不替代完整聊天记录。
CREATE TABLE IF NOT EXISTS `agent_context_snapshot` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `session_id` bigint NOT NULL COMMENT '关联 agent_session.id',
  `session_code` varchar(191) NOT NULL COMMENT '会话业务编码',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `context_version` int NOT NULL COMMENT '上下文版本号，从1开始递增',
  `compression_trigger` varchar(32) NOT NULL DEFAULT 'MESSAGE_THRESHOLD' COMMENT '压缩触发方式：MESSAGE_THRESHOLD/TOKEN_THRESHOLD/MANUAL/SESSION_END',
  `source_message_from` int NOT NULL COMMENT '本快照覆盖的起始消息序号',
  `source_message_to` int NOT NULL COMMENT '本快照覆盖的结束消息序号',
  `summary_text` text NOT NULL COMMENT '给大模型续聊使用的自然语言摘要',
  `structured_memory_json` json DEFAULT NULL COMMENT '结构化记忆：目标、事实、偏好、未解决问题',
  `open_questions_json` json DEFAULT NULL COMMENT '尚未解决的问题',
  `entity_memory_json` json DEFAULT NULL COMMENT '景区、景点、预约、路线、日期等实体记忆',
  `profile_signal_json` json DEFAULT NULL COMMENT '压缩过程中提取的画像信号',
  `token_estimate` int DEFAULT NULL COMMENT '摘要内容的token估算值',
  `model_name` varchar(100) DEFAULT NULL COMMENT '生成该快照所用模型名称',
  `quality_score` decimal(5,2) DEFAULT NULL COMMENT '可选的质量评分',
  `is_active` tinyint NOT NULL DEFAULT 1 COMMENT '是否为当前有效快照：1-是，0-否',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_agent_context_session_version` (`session_id`, `context_version`),
  KEY `idx_agent_context_session_id` (`session_id`),
  KEY `idx_agent_context_user_id` (`user_id`),
  KEY `idx_agent_context_active` (`session_id`, `is_active`),
  CONSTRAINT `fk_agent_context_session` FOREIGN KEY (`session_id`) REFERENCES `agent_session` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Agent上下文压缩快照表';

-- Agent 维护的长期用户数字画像聚合结果。
CREATE TABLE IF NOT EXISTS `agent_user_profile` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `profile_version` int NOT NULL DEFAULT 1 COMMENT '画像版本号',
  `profile_name` varchar(100) DEFAULT NULL COMMENT '画像名称，例如亲子用户、文化深度游用户',
  `interest_tags` json DEFAULT NULL COMMENT '长期兴趣标签',
  `focus_topics` json DEFAULT NULL COMMENT '高频关注话题',
  `service_needs` json DEFAULT NULL COMMENT '稳定的服务需求',
  `knowledge_gaps` json DEFAULT NULL COMMENT '常见知识缺口或补充点',
  `travel_style` varchar(50) DEFAULT NULL COMMENT '出游风格',
  `activity_level` varchar(50) DEFAULT NULL COMMENT '活跃度等级',
  `sentiment_tendency` varchar(30) DEFAULT NULL COMMENT '情绪倾向：positive/neutral/negative',
  `sentiment_score_avg` decimal(6,2) DEFAULT NULL COMMENT '平均情绪分数',
  `decision_style` varchar(50) DEFAULT NULL COMMENT '决策风格，例如快决策、谨慎型、价格敏感型',
  `companions_preference` json DEFAULT NULL COMMENT '同行人偏好',
  `preferred_scenic_areas` json DEFAULT NULL COMMENT '近期偏好的景区',
  `profile_summary` text COMMENT '可直接用于Prompt拼接的画像摘要',
  `profile_json` json DEFAULT NULL COMMENT '完整结构化画像快照',
  `source_session_count` int NOT NULL DEFAULT 0 COMMENT '参与聚合的会话数',
  `last_session_id` bigint DEFAULT NULL COMMENT '最近一次参与画像更新的会话ID',
  `last_profiled_at` datetime DEFAULT NULL COMMENT '最近画像更新时间',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_agent_user_profile_user_id` (`user_id`),
  KEY `idx_agent_user_profile_last_profiled_at` (`last_profiled_at`),
  KEY `idx_agent_user_profile_travel_style` (`travel_style`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Agent用户数字画像聚合表';

-- 会话级画像抽取结果，便于审计和后续重新聚合。
CREATE TABLE IF NOT EXISTS `agent_user_profile_snapshot` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `session_id` bigint NOT NULL COMMENT '关联 agent_session.id',
  `session_code` varchar(191) NOT NULL COMMENT '会话业务编码',
  `snapshot_type` varchar(32) NOT NULL DEFAULT 'SESSION' COMMENT '快照类型：SESSION/DAILY/MANUAL',
  `interest_tags` json DEFAULT NULL COMMENT '会话级兴趣标签',
  `focus_topics` json DEFAULT NULL COMMENT '会话级关注话题',
  `service_needs` json DEFAULT NULL COMMENT '会话级服务需求',
  `knowledge_gaps` json DEFAULT NULL COMMENT '会话级知识缺口',
  `sentiment_label` varchar(30) DEFAULT NULL COMMENT '会话情绪标签',
  `sentiment_score` decimal(6,2) DEFAULT NULL COMMENT '会话情绪分数',
  `profile_signal_json` json DEFAULT NULL COMMENT '原始画像抽取信号',
  `summary_text` text COMMENT '会话画像摘要',
  `model_name` varchar(100) DEFAULT NULL COMMENT '画像抽取所用模型名称',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_agent_profile_snapshot_user_id` (`user_id`),
  KEY `idx_agent_profile_snapshot_session_id` (`session_id`),
  KEY `idx_agent_profile_snapshot_create_time` (`create_time`),
  CONSTRAINT `fk_agent_profile_snapshot_session` FOREIGN KEY (`session_id`) REFERENCES `agent_session` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='Agent会话级画像快照表';

SET FOREIGN_KEY_CHECKS = 1;
