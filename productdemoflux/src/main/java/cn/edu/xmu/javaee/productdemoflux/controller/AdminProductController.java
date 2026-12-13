//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux.controller;

import cn.edu.xmu.javaee.core.exception.BusinessException;
import cn.edu.xmu.javaee.core.model.ReturnNo;
import cn.edu.xmu.javaee.core.model.ReturnObject;
import cn.edu.xmu.javaee.core.model.UserToken;
import cn.edu.xmu.javaee.core.util.JacksonUtil;
import cn.edu.xmu.javaee.productdemoflux.service.ProductService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

import java.util.Locale;
import java.util.Objects;

/**
 * 商品控制器（WebFlux）：与 productdemoaop 的 AdminProductController.getProductById 路径、参数、状态码和返回 JSON 相同。
 */
@RestController
@RequestMapping(value = "/shops/{shopId}", produces = "application/json;charset=UTF-8")
@Slf4j
@RequiredArgsConstructor
public class AdminProductController {

    /** 当前用户放在请求属性中的名字（Spring MVC 版放在请求作用域的 RequestVariables 中） */
    public static final String USER_ATTRIBUTE = "user";

    private final ProductService productService;
    private final ReturnObjectResponses responses;

    @GetMapping("/products/{id}")
    public Mono<ResponseEntity<ReturnObject>> getProductById(@PathVariable Long shopId, @PathVariable("id") Long id,
                                                             ServerWebExchange exchange) {
        Locale locale = this.responses.locale(exchange);
        // 与 ControllerAspect 相同：有 Authorization 头时解析出用户，供后续使用（本接口不做权限判断）
        String authorization = exchange.getRequest().getHeaders().getFirst("Authorization");
        if (Objects.nonNull(authorization) && !authorization.isBlank()) {
            UserToken user = JacksonUtil.toObj(authorization, UserToken.class);
            log.debug("getProductById: user = {}", user);
            exchange.getAttributes().put(USER_ATTRIBUTE, user);
        }
        return this.productService.retrieveSimpleProductByID(shopId, id)
                .map(productVo -> new ReturnObject(ReturnNo.OK, this.responses.message(ReturnNo.OK.getMessage(), locale), productVo))
                .onErrorResume(BusinessException.class, exception -> {
                    log.info("getProductById: BusinessException， errno = {}", exception.getErrno());
                    return Mono.just(this.responses.fromException(exception, locale));
                })
                .map(this.responses::toResponse);
    }
}
