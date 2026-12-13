//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux.controller;

import cn.edu.xmu.javaee.core.exception.BusinessException;
import cn.edu.xmu.javaee.core.model.ReturnNo;
import cn.edu.xmu.javaee.core.model.ReturnObject;
import cn.edu.xmu.javaee.core.util.JacksonUtil;
import lombok.RequiredArgsConstructor;
import org.springframework.context.MessageSource;
import org.springframework.context.support.MessageSourceAccessor;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.server.ServerWebExchange;

import java.util.List;
import java.util.Locale;
import java.util.Objects;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

/**
 * WebFlux 版对 core 中 ControllerAspect 的等价实现：
 * 把业务异常转成 ReturnObject，按 ReturnNo 设置 HTTP 状态码，并给出国际化的 errmsg。
 * Spring MVC 版用 AOP 环绕控制器方法并修改 HttpServletResponse；WebFlux 没有 Servlet 响应对象，
 * 因此在控制器返回的 Mono 上完成同样的映射。
 */
@Component
@RequiredArgsConstructor
public class ReturnObjectResponses {

    private static final MediaType JSON_UTF8 = MediaType.parseMediaType("application/json;charset=UTF-8");
    private static final Pattern ARG_PATTERN = Pattern.compile("\\$\\{(.*?)\\}");

    private final MessageSource messageSource;

    /**
     * 请求的语言：与 Spring MVC 一致，取 Accept-Language，没有时用 JVM 默认语言
     */
    public Locale locale(ServerWebExchange exchange) {
        Locale locale = exchange.getLocaleContext().getLocale();
        return Objects.nonNull(locale) ? locale : Locale.getDefault();
    }

    public String message(String code, Locale locale) {
        return this.messageSource.getMessage(code, null, locale);
    }

    public ReturnObject fromException(BusinessException exception, Locale locale) {
        return new ReturnObject(exception.getErrno(), this.getI18nMessage(exception, new MessageSourceAccessor(this.messageSource, locale)));
    }

    public ResponseEntity<ReturnObject> toResponse(ReturnObject retVal) {
        return ResponseEntity.status(httpStatus(retVal.getCode())).contentType(JSON_UTF8).body(retVal);
    }

    /**
     * 与 ControllerAspect.changeHttpStatus 相同的映射
     */
    static HttpStatus httpStatus(ReturnNo code) {
        switch (code) {
            case CREATED:
                return HttpStatus.CREATED;
            case RESOURCE_ID_NOTEXIST:
                return HttpStatus.NOT_FOUND;
            case AUTH_INVALID_JWT:
            case AUTH_JWT_EXPIRED:
            case AUTH_NEED_LOGIN:
            case AUTH_ID_NOTEXIST:
            case AUTH_USER_FORBIDDEN:
            case AUTH_INVALID_ACCOUNT:
                return HttpStatus.UNAUTHORIZED;
            case INTERNAL_SERVER_ERR:
                return HttpStatus.INTERNAL_SERVER_ERROR;
            case FIELD_NOTVALID:
            case IMG_FORMAT_ERROR:
            case IMG_SIZE_EXCEED:
            case PARAMETER_MISSED:
            case INCONSISTENT_DATA:
                return HttpStatus.BAD_REQUEST;
            case RESOURCE_ID_OUTSCOPE:
            case AUTH_NO_RIGHT:
                return HttpStatus.FORBIDDEN;
            default:
                return HttpStatus.OK;
        }
    }

    /**
     * 与 ControllerAspect.getI18nMessage 相同
     */
    private String getI18nMessage(BusinessException e, MessageSourceAccessor messageSourceAccessor) {
        String message = e.getMessage();
        String errMsg = e.getErrno().getMessage();
        if (Objects.isNull(message)) {
            message = messageSourceAccessor.getMessage(errMsg);
        } else {
            if (StringUtils.startsWithIgnoreCase(message, "[") && StringUtils.endsWithIgnoreCase(message, "]")) {
                List<String> args = JacksonUtil.parseObjectList(message, String.class).stream().map(arg -> {
                    Matcher matcher = ARG_PATTERN.matcher(arg);
                    String parsedArg = arg;
                    if (matcher.find()) {
                        parsedArg = messageSourceAccessor.getMessage(matcher.group(1));
                    }
                    return parsedArg;
                }).collect(Collectors.toList());
                message = messageSourceAccessor.getMessage(errMsg, args.toArray());
            }
        }
        return message;
    }
}
