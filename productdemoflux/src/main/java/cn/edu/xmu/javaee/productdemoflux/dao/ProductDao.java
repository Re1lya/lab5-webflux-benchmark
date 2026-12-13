//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux.dao;

import cn.edu.xmu.clonefactory.util.CloneFactory;
import cn.edu.xmu.javaee.core.exception.BusinessException;
import cn.edu.xmu.javaee.core.model.ReturnNo;
import cn.edu.xmu.javaee.core.util.JacksonUtil;
import cn.edu.xmu.javaee.productdemoflux.dao.bo.Product;
import cn.edu.xmu.javaee.productdemoflux.mapper.ProductPoMapper;
import cn.edu.xmu.javaee.productdemoflux.mapper.po.ProductPo;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Repository;
import reactor.core.publisher.Mono;

import java.util.Objects;

import static cn.edu.xmu.javaee.core.model.Constants.PLATFORM;

/**
 * 商品 DAO：与 productdemoaop 的 ProductDao.findSimpleProductById 逻辑相同，
 * 只是把阻塞的 JPA 调用换成返回 Mono 的 R2DBC 调用。
 */
@Repository
@Slf4j
@RequiredArgsConstructor
public class ProductDao {

    private final ProductPoMapper productPoMapper;

    /**
     * 用 id 找 Product 对象（不关联其他对象）
     *
     * @param shopId    商铺id
     * @param productId 产品id
     * @return Product 对象；不存在为 RESOURCE_ID_NOTEXIST，不属于本商铺为 RESOURCE_ID_OUTSCOPE
     */
    public Mono<Product> findSimpleProductById(Long shopId, Long productId) {
        return this.findPoById(shopId, productId)
                .map(productPo -> CloneFactory.copy(new Product(), productPo))
                .doOnNext(product -> log.debug("findSimpleProductById: product = {}", product))
                // 与 core 中 DaoAspect 的处理相同：业务异常原样抛出，其他异常转成 INTERNAL_SERVER_ERR
                .onErrorMap(e -> !(e instanceof BusinessException), e -> {
                    log.error("findSimpleProductById: shopId = {}, productId = {}, e = {}", shopId, productId, e);
                    return new BusinessException(ReturnNo.INTERNAL_SERVER_ERR, e.getMessage());
                });
    }

    /**
     * 找到 po 对象，判断对象是否存在以及是否属于本商铺
     */
    private Mono<ProductPo> findPoById(Long shopId, Long productId) {
        return this.productPoMapper.findById(productId)
                .switchIfEmpty(Mono.error(() -> new BusinessException(ReturnNo.RESOURCE_ID_NOTEXIST,
                        JacksonUtil.toJson(new String[]{"${product}", productId.toString()}))))
                .flatMap(productPo -> {
                    log.debug("findPoById: shopId = {}, productPo = {}", shopId, productPo);
                    if (!Objects.equals(shopId, productPo.getShopId()) && !PLATFORM.equals(shopId)) {
                        String[] objects = new String[]{"${product}", productId.toString(), shopId.toString()};
                        return Mono.error(new BusinessException(ReturnNo.RESOURCE_ID_OUTSCOPE, JacksonUtil.toJson(objects)));
                    }
                    return Mono.just(productPo);
                });
    }
}
