// Modified from mall-swarm (Apache-2.0) for the monolith; see NOTICE.
package com.macro.mall.demo.controller;

/**
 * Created by macro on 2019/10/18.
 */

import com.macro.mall.common.api.CommonResult;
import com.macro.mall.demo.dto.UmsAdminLoginParam;
import com.macro.mall.monolith.InternalClients;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.*;

/**
 * Feign调用mall-admin接口示例
 */
@Tag(name = "FeignAdminController", description = "Feign调用mall-admin接口示例")
@RestController
@RequestMapping("/feign/admin")
public class FeignAdminController {
    @Autowired
    private InternalClients adminService;

    @Operation(summary = "后台管理员登录")
    @PostMapping("/login")
    public CommonResult login(@RequestBody UmsAdminLoginParam loginParam) {
        try { return adminService.adminLogin(loginParam.getUsername(), loginParam.getPassword()); } catch (Exception e) { throw new RuntimeException(e); }
    }

    @Operation(summary = "获取商品列表")
    @GetMapping("/getBrandList")
    public CommonResult getBrandList(){
        return adminService.brandListAll();
    }
}
