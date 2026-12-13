//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * 商品查询的 Spring WebFlux + Spring Data R2DBC 版本。
 * 与 productdemoaop（Spring MVC + Spring Data JPA）使用同一数据库、同一 URL 和同样的返回 JSON。
 */
@SpringBootApplication(scanBasePackages = {"cn.edu.xmu.javaee.productdemoflux"})
public class ProductDemoFluxApplication {

    public static void main(String[] args) {
        SpringApplication.run(ProductDemoFluxApplication.class, args);
    }
}
