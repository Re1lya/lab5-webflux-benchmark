//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux.dao.bo;

import cn.edu.xmu.javaee.productdemoflux.mapper.po.ProductPo;
import cn.edu.xmu.clonefactory.CopyFrom;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

/**
 * 商品业务对象，字段与 productdemoaop 的 Product 相同（本实验只用到从 ProductPo 复制）。
 */
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
@CopyFrom({ProductPo.class})
public class Product {
    private Long id;
    private Long shopId;
    private String name;
    private Long originalPrice;
    private Long weight;
    private String barcode;
    private String unit;
    private String originPlace;
    private Integer commissionRatio;
    private Long freeThreshold;
    private Byte status;
    private Long creatorId;
    private String creatorName;
    private Long modifierId;
    private String modifierName;
    private LocalDateTime gmtCreate;
    private LocalDateTime gmtModified;
}
