# 接口一致性检查

两种实现依次运行在 CDWY1 的 8080 端口，用同一组请求各记录一次后逐条比较状态码、Content-Type 和响应正文。

- 请求数：3940（products.csv 中的全部商品，前 20 个另加 Accept-Language: zh-CN；另有 4 种异常情况各两种语言）
- 完全相同：3940；不同：0
- 相同请求的状态码分布：200 × 3934，400 × 2，403 × 2，404 × 2

## 异常情况的返回（两种实现相同）

| 情况 | 语言 | 状态码 | 响应正文 |
| --- | --- | --- | --- |
| 商品不存在（/shops/10/products/999999） | 默认 | 404 | `{"errmsg":"\"Productobject (id=999999) is not exist","errno":4}` |
| 商品不存在（/shops/10/products/999999） | zh-CN | 404 | `{"errmsg":"\"产品对象(id=999999)不存在","errno":4}` |
| 超出商铺范围（/shops/1/products/1550） | 默认 | 403 | `{"errmsg":"Object Product(id = 1550) exceeds the range of shopid = 1）","errno":17}` |
| 超出商铺范围（/shops/1/products/1550） | zh-CN | 403 | `{"errmsg":"产品对象(id = 1550)超出商铺（id = 1）的操作范围","errno":17}` |
| 平台管理员（shopId=0）（/shops/0/products/1550） | 默认 | 200 | `{"data":{"id":1550,"shopId":10,"name":"欢乐家久宝桃罐头","originalPrice":59337,"weight":700,"barcode":"6924254673572","unit":"瓶","originPlace":"广东","gmtCreate":"2021-11-11T13:12:48"},"errmsg":"Success","errno":0}` |
| 平台管理员（shopId=0）（/shops/0/products/1550） | zh-CN | 200 | `{"data":{"id":1550,"shopId":10,"name":"欢乐家久宝桃罐头","originalPrice":59337,"weight":700,"barcode":"6924254673572","unit":"瓶","originPlace":"广东","gmtCreate":"2021-11-11T13:12:48"},"errmsg":"成功","errno":0}` |
| id 不是数字（/shops/10/products/abc） | 默认 | 400 | `{"errmsg":"For input string: \"abc\"","errno":3}` |
| id 不是数字（/shops/10/products/abc） | zh-CN | 400 | `{"errmsg":"For input string: \"abc\"","errno":3}` |

## 正常返回示例（/shops/10/products/1550）

```json
{"data":{"id":1550,"shopId":10,"name":"欢乐家久宝桃罐头","originalPrice":59337,"weight":700,"barcode":"6924254673572","unit":"瓶","originPlace":"广东","gmtCreate":"2021-11-11T13:12:48"},"errmsg":"Success","errno":0}
```
