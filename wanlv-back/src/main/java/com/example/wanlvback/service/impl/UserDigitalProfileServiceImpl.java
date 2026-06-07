package com.example.wanlvback.service.impl;

import com.example.wanlvback.constant.MessageConstant;
import com.example.wanlvback.exception.BaseException;
import com.example.wanlvback.pojo.vo.UserDigitalProfileVO;
import com.example.wanlvback.service.UserDigitalProfileService;
import com.example.wanlvback.utils.AgentChatHttpUtil;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;


@Service
@Slf4j
public class UserDigitalProfileServiceImpl implements UserDigitalProfileService {

    @Autowired
    private AgentChatHttpUtil agentChatHttpUtil;

    @Override
    public UserDigitalProfileVO getByUserId(Long userId) {
        if (userId == null) {
            throw new BaseException(MessageConstant.USER_ID_REQUIRED);
        }
        return agentChatHttpUtil.requestUserProfile(userId);
    }

    @Override
    public UserDigitalProfileVO refreshByUserId(Long userId) {
        return getByUserId(userId);
    }
}
