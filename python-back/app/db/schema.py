from __future__ import annotations

from sqlalchemy import text

from app.core.config import settings
from app.db.session import engine


def init_business_schema(*, force: bool = False) -> None:
    if not settings.wanlv_schema_auto_init and not force:
        return

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                create table if not exists session_analysis_report (
                    id bigint not null auto_increment comment '主键ID',
                    session_code varchar(191) not null comment 'Agent会话业务编码',
                    user_id bigint null comment '用户ID',
                    report_date date null comment '日报日期',
                    tenant_id varchar(64) null comment '租户ID',
                    app_code varchar(64) null comment '应用编码',
                    assistant_code varchar(64) null comment '助手编码',
                    channel varchar(32) null comment '会话渠道',
                    end_user_id varchar(100) null comment '终端用户标识',
                    context_version int null comment 'Agent上下文版本',
                    has_snapshot tinyint not null default 1 comment 'Agent是否已有快照',
                    summary text null comment '会话总结',
                    overall_sentiment varchar(30) null comment '整体情绪',
                    sentiment_score decimal(8,2) null comment '情绪分数',
                    focus_topics_json json null comment '关注话题',
                    interest_tags_json json null comment '兴趣标签',
                    service_suggestions_json json null comment '服务建议',
                    knowledge_gap_points_json json null comment '知识缺口',
                    analysis_json json null comment '完整分析结果',
                    source varchar(32) not null default 'agent_snapshot' comment '结果来源',
                    create_time datetime not null default current_timestamp comment '创建时间',
                    update_time datetime not null default current_timestamp on update current_timestamp comment '更新时间',
                    primary key (id),
                    unique key uk_session_analysis_context (session_code, context_version),
                    key idx_session_analysis_user_date (user_id, report_date),
                    key idx_session_analysis_report_date (report_date),
                    key idx_session_analysis_session_code (session_code)
                ) engine=InnoDB default charset=utf8mb4 collate=utf8mb4_0900_ai_ci comment='会话分析业务结果索引表'
                """
            )
        )
        connection.execute(
            text(
                """
                create table if not exists knowledge_content_document (
                    id bigint not null auto_increment comment '主键ID',
                    filename varchar(255) not null comment '知识文档文件名',
                    file_type varchar(20) not null comment '文档类型',
                    content longtext not null comment '文档正文',
                    content_hash char(32) not null comment '正文MD5',
                    status tinyint not null default 1 comment '状态：1有效，0已删除',
                    source varchar(32) not null default 'python-back' comment '内容来源',
                    create_time datetime not null default current_timestamp comment '创建时间',
                    update_time datetime not null default current_timestamp on update current_timestamp comment '更新时间',
                    primary key (id),
                    unique key uk_knowledge_content_filename (filename),
                    key idx_knowledge_content_status (status),
                    key idx_knowledge_content_hash (content_hash)
                ) engine=InnoDB default charset=utf8mb4 collate=utf8mb4_0900_ai_ci comment='业务知识文档表'
                """
            )
        )
