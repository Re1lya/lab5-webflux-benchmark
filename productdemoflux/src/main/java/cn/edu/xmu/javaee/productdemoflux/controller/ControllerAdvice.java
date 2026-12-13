//School of Informatics Xiamen University, GPL-3.0 license
package cn.edu.xmu.javaee.productdemoflux.controller;

import cn.edu.xmu.javaee.core.model.ReturnNo;
import cn.edu.xmu.javaee.core.model.ReturnObject;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/**
 * 与 core 中 ControllerAdvice 对本接口起作用的部分相同：路径参数不是数字时返回 400 和 FIELD_NOTVALID。
 */
@RestControllerAdvice
@Slf4j
public class ControllerAdvice {

    @ResponseStatus(code = HttpStatus.BAD_REQUEST)
    @ExceptionHandler(value = NumberFormatException.class)
    public ReturnObject numberFormatException(NumberFormatException exception) {
        log.debug("numberFormatNotValid: msg = {}", exception.getMessage());
        return new ReturnObject(ReturnNo.FIELD_NOTVALID, exception.getMessage());
    }
}
