package com.macro.mall.monolith;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.macro.mall.common.api.CommonResult;
import com.macro.mall.common.exception.GlobalExceptionHandler;
import com.macro.mall.controller.PmsBrandController;
import com.macro.mall.controller.UmsAdminController;
import com.macro.mall.dto.UmsAdminLoginParam;
import com.macro.mall.portal.controller.OmsCartItemController;
import com.macro.mall.portal.controller.UmsMemberController;
import com.macro.mall.search.controller.EsProductController;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.stereotype.Component;
import org.springframework.validation.BeanPropertyBindingResult;
import org.springframework.validation.Validator;
import org.springframework.web.bind.MethodArgumentNotValidException;

/**
 * In-process replacement for the Feign clients (FeignAdminService, FeignPortalService, FeignSearchService).
 */
@Component
public class InternalClients {
    @Autowired
    private UmsAdminController adminController;
    @Autowired
    private PmsBrandController brandController;
    @Autowired
    private UmsMemberController memberController;
    @Autowired
    private OmsCartItemController cartController;
    @Autowired
    private EsProductController searchController;
    @Autowired
    private Validator validator;
    @Autowired
    private GlobalExceptionHandler exceptionHandler;
    @Autowired
    @Qualifier("portalObjectMapper")
    private ObjectMapper portalObjectMapper;

    public CommonResult adminLogin(String username, String password) throws Exception {
        UmsAdminLoginParam param = new UmsAdminLoginParam();
        param.setUsername(username);
        param.setPassword(password);
        BeanPropertyBindingResult errors = new BeanPropertyBindingResult(param, "umsAdminLoginParam");
        validator.validate(param, errors);
        if (errors.hasErrors()) {
            return exceptionHandler.handleValidException(new MethodArgumentNotValidException(
                    new org.springframework.core.MethodParameter(
                            UmsAdminController.class.getMethod("login", UmsAdminLoginParam.class), 0), errors));
        }
        return adminController.login(param);
    }

    public CommonResult brandListAll() {
        return brandController.getList();
    }

    public CommonResult portalLogin(String username, String password) {
        return viaPortalJson(memberController.login(username, password));
    }

    public CommonResult cartList() {
        return viaPortalJson(cartController.list());
    }

    public CommonResult search(String keyword, Integer pageNum, Integer pageSize) {
        return searchController.search(keyword, pageNum, pageSize);
    }

    /** mall-portal answered Feign calls with NON_NULL JSON; reproduce that round trip. */
    private CommonResult viaPortalJson(CommonResult result) {
        return portalObjectMapper.convertValue(result, CommonResult.class);
    }
}
