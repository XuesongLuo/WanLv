package com.example.wanlvback.task;

import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;


@Component
@Slf4j
public class SessionAnalysisScheduleTask {

    @Scheduled(cron = "${wanlv.agent.daily-analysis-cron:59 59 23 * * ?}",
            zone = "${wanlv.agent.daily-analysis-zone:Asia/Shanghai}")
    public void analyzeDailySessions() {
        log.info("back 端本地会话日报任务已停用，相关能力已迁移至 Agent 服务");
    }
}
