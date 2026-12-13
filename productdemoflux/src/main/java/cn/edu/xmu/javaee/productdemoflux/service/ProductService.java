//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux.service;

import cn.edu.xmu.clonefactory.util.CloneFactory;
import cn.edu.xmu.javaee.productdemoflux.dao.ProductDao;
import cn.edu.xmu.javaee.productdemoflux.service.vo.ProductVo;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;

/**
 * 商品服务：与 productdemoaop 的 ProductService.retrieveSimpleProductByID 相同。
 */
@Service
@Slf4j
@RequiredArgsConstructor
public class ProductService {

    private final ProductDao productDao;

    /**
     * 获取某个商品信息，仅展示相关内容
     *
     * @param shopId 商铺id
     * @param id     商品id
     * @return 商品对象
     */
    public Mono<ProductVo> retrieveSimpleProductByID(Long shopId, Long id) {
        assert shopId != null && id != null;
        log.debug("retrieveSimpleProductByID: shopId = {}, id = {}", shopId, id);
        return this.productDao.findSimpleProductById(shopId, id)
                .map(product -> CloneFactory.copy(new ProductVo(), product));
    }
}
