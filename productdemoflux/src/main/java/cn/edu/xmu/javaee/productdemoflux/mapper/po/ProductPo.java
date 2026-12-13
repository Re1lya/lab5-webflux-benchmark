package cn.edu.xmu.javaee.productdemoflux.mapper.po;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.ToString;
import org.springframework.data.annotation.Id;
import org.springframework.data.relational.core.mapping.Table;

import java.time.LocalDateTime;

/**
 * goods_product 表的持久化对象（Spring Data R2DBC）。
 * 字段与 productdemoaop 的 JPA 实体 ProductPo 一一对应，列名按驼峰转下划线映射（shopId → shop_id）。
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@ToString
@Table("goods_product")
public class ProductPo {
    @Id
    private Long id;
    private Long shopId;
    private Long categoryId;
    private Long templateId;
    private String name;
    private Long originalPrice;
    private Long weight;
    private String barcode;
    private String unit;
    private String originPlace;
    private String creator;
    private String modifier;
    private LocalDateTime gmtCreate;
    private LocalDateTime gmtModified;
    private Byte status;
    private Integer commissionRatio;
    private Long shopLogisticId;
    private Long freeThreshold;
}
