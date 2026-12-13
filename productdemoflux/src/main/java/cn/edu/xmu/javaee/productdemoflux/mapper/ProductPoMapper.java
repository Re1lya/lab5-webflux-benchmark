package cn.edu.xmu.javaee.productdemoflux.mapper;

import cn.edu.xmu.javaee.productdemoflux.mapper.po.ProductPo;
import org.springframework.data.repository.Repository;
import reactor.core.publisher.Mono;

/**
 * 商品 Repository（Spring Data R2DBC）。
 * 只声明本实验用到的按主键查询，与 JPA 版 ProductPoMapper.findById 执行同一条 SQL：
 * SELECT ... FROM goods_product WHERE id = ?
 */
public interface ProductPoMapper extends Repository<ProductPo, Long> {
    Mono<ProductPo> findById(Long id);
}
