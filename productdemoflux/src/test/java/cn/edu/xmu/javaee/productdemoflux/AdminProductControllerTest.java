//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux;

import cn.edu.xmu.javaee.core.exception.BusinessException;
import cn.edu.xmu.javaee.core.model.ReturnNo;
import cn.edu.xmu.javaee.core.util.JacksonUtil;
import cn.edu.xmu.javaee.productdemoflux.controller.AdminProductController;
import cn.edu.xmu.javaee.productdemoflux.controller.ReturnObjectResponses;
import cn.edu.xmu.javaee.productdemoflux.service.ProductService;
import cn.edu.xmu.javaee.productdemoflux.service.vo.ProductVo;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webflux.test.autoconfigure.WebFluxTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.reactive.server.WebTestClient;
import reactor.core.publisher.Mono;

import static org.mockito.Mockito.when;

/**
 * 管理员查询商品信息：状态码与返回 JSON 应与 productdemoaop 相同
 */
@WebFluxTest(AdminProductController.class)
@Import(ReturnObjectResponses.class)
class AdminProductControllerTest {

    @Autowired
    private WebTestClient client;

    @MockitoBean
    private ProductService productService;

    @Test
    void getProductByIdReturnsProduct() {
        ProductVo vo = ProductVo.builder().id(1550L).shopId(10L).name("欢乐家久宝桃罐头").originalPrice(59337L).build();
        when(productService.retrieveSimpleProductByID(10L, 1550L)).thenReturn(Mono.just(vo));
        client.get().uri("/shops/10/products/1550").header("Accept-Language", "zh-CN").exchange()
                .expectStatus().isOk()
                .expectHeader().contentType("application/json;charset=UTF-8")
                .expectBody()
                .jsonPath("$.errno").isEqualTo(0)
                .jsonPath("$.errmsg").isEqualTo("成功")
                .jsonPath("$.data.id").isEqualTo(1550)
                .jsonPath("$.data.shopId").isEqualTo(10)
                .jsonPath("$.data.skuSn").doesNotExist();
    }

    @Test
    void getProductByIdReturns404WhenMissing() {
        when(productService.retrieveSimpleProductByID(10L, 999999L)).thenReturn(Mono.error(new BusinessException(
                ReturnNo.RESOURCE_ID_NOTEXIST, JacksonUtil.toJson(new String[]{"${product}", "999999"}))));
        client.get().uri("/shops/10/products/999999").header("Accept-Language", "zh-CN").exchange()
                .expectStatus().isNotFound()
                .expectBody()
                .jsonPath("$.errno").isEqualTo(4)
                .jsonPath("$.errmsg").isEqualTo("\"产品对象(id=999999)不存在")
                .jsonPath("$.data").doesNotExist();
    }

    @Test
    void getProductByIdReturns403OutOfShop() {
        when(productService.retrieveSimpleProductByID(1L, 1550L)).thenReturn(Mono.error(new BusinessException(
                ReturnNo.RESOURCE_ID_OUTSCOPE, JacksonUtil.toJson(new String[]{"${product}", "1550", "1"}))));
        client.get().uri("/shops/1/products/1550").header("Accept-Language", "zh-CN").exchange()
                .expectStatus().isForbidden()
                .expectBody()
                .jsonPath("$.errno").isEqualTo(17)
                .jsonPath("$.errmsg").isEqualTo("产品对象(id = 1550)超出商铺（id = 1）的操作范围");
    }

    @Test
    void getProductByIdReturns400ForNonNumericId() {
        client.get().uri("/shops/10/products/abc").exchange()
                .expectStatus().isBadRequest()
                .expectBody()
                .jsonPath("$.errno").isEqualTo(3)
                .jsonPath("$.errmsg").isEqualTo("For input string: \"abc\"");
    }
}
