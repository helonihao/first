package com.yupi.aicodehelper;

import com.yupi.aicodehelper.ai.AICodeHelper;
import dev.langchain4j.data.message.ImageContent;
import dev.langchain4j.data.message.TextContent;
import dev.langchain4j.data.message.UserMessage;
import jakarta.annotation.Resource;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest
class AiCodeHelperApplicationTests {

    @Resource
    private AICodeHelper aiCodeHelper;

    @Test
    void chat() {
        aiCodeHelper.chat("哈喽你好,我是程序员");
    }


    @Test
    void chatWithMessage() {
        UserMessage userMessage = UserMessage.from(
                TextContent.from("描述图片"),
                ImageContent.from("https://www.codefather.cn/logo.png")

        );
        aiCodeHelper.chatWithMessage(userMessage);
    }
}
