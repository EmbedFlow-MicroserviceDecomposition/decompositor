// Modified from mall-swarm (Apache-2.0) for the monolith; see NOTICE.
package com.macro.mall.auth.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.macro.mall.common.api.CommonResult;
import com.macro.mall.common.constant.AuthConstant;
import com.macro.mall.common.exception.GlobalExceptionHandler;
import com.macro.mall.controller.UmsAdminController;
import com.macro.mall.dto.UmsAdminLoginParam;
import com.macro.mall.portal.controller.UmsMemberController;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.stereotype.Controller;
import org.springframework.validation.BeanPropertyBindingResult;
import org.springframework.validation.Validator;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseBody;

/**
 * 统一认证授权接口 (the former Feign calls to mall-admin /admin/login and mall-portal /sso/login are in-process)
 */
@Controller
@Tag(name = "AuthController", description = "统一认证授权接口")
@RequestMapping("/auth")
public class AuthController {
    @Autowired
    private UmsAdminController adminController;
    @Autowired
    private UmsMemberController memberController;
    @Autowired
    private Validator validator;
    @Autowired
    private GlobalExceptionHandler exceptionHandler;
    @Autowired
    @Qualifier("portalObjectMapper")
    private ObjectMapper portalObjectMapper;

    @Operation(summary = "登录以后返回token")
    @RequestMapping(value = "/login", method = RequestMethod.POST)
    @ResponseBody
    public CommonResult login(@RequestParam String clientId,
                              @RequestParam String username,
                              @RequestParam String password) throws Exception {
        if (AuthConstant.ADMIN_CLIENT_ID.equals(clientId)) {
            UmsAdminLoginParam loginParam = new UmsAdminLoginParam();
            loginParam.setUsername(username);
            loginParam.setPassword(password);
            // admin /admin/login validates @Validated @RequestBody
            BeanPropertyBindingResult errors = new BeanPropertyBindingResult(loginParam, "umsAdminLoginParam");
            validator.validate(loginParam, errors);
            if (errors.hasErrors()) {
                return exceptionHandler.handleValidException(new MethodArgumentNotValidException(
                        new org.springframework.core.MethodParameter(
                                UmsAdminController.class.getMethod("login", UmsAdminLoginParam.class), 0), errors));
            }
            return adminController.login(loginParam);
        } else if (AuthConstant.PORTAL_CLIENT_ID.equals(clientId)) {
            CommonResult result = memberController.login(username, password);
            // the original received the portal response as (NON_NULL) JSON over Feign
            return portalObjectMapper.convertValue(result, CommonResult.class);
        } else {
            return CommonResult.failed("clientId不正确");
        }
    }
}
