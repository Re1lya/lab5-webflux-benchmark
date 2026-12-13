//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux.service.vo;

import cn.edu.xmu.clonefactory.CopyFrom;
import cn.edu.xmu.javaee.productdemoflux.dao.bo.Product;
import com.fasterxml.jackson.annotation.JsonInclude;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.ToString;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 返回给前端的商品对象，字段与 productdemoaop 的 ProductVo 相同（null 字段不输出）。
 * otherProduct、onsaleList 在“管理员查询商品信息”中不填充，与 JPA 版一样始终为 null。
 */
@Data
@JsonInclude(JsonInclude.Include.NON_NULL)
@AllArgsConstructor
@NoArgsConstructor
@Builder
@ToString
@CopyFrom(Product.class)
public class ProductVo {
    private Long id;
    private Long shopId;
    private String skuSn;
    private String name;
    private Long originalPrice;
    private Long weight;
    private String barcode;
    private String unit;
    private String originPlace;
    @CopyFrom.Exclude(Product.class)
    private List<Object> otherProduct;
    @CopyFrom.Exclude(Product.class)
    private List<Object> onsaleList;
    private String creator;
    private String modifier;
    private LocalDateTime gmtCreate;
    private LocalDateTime gmtModified;
}
