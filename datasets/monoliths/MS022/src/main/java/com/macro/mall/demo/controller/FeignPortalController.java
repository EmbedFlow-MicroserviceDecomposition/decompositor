// Modified from mall-swarm (Apache-2.0) for the monolith; see NOTICE.
package com.macro.mall.demo.controller;

import com.macro.mall.common.api.CommonResult;
import com.macro.mall.monolith.InternalClients;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.*;

/**
 * Feign调用mall-portal接口示例
 * Created by macro on 2019/10/18.
 */
@Tag(name = "FeignPortalController", description = "Feign调用mall-portal接口示例")
@RestController
@RequestMapping("/feign/portal")
public class FeignPortalController {

    @Autowired
    private InternalClients portalService;

    @Operation(summary = "前台会员列表登录")
    @PostMapping("/login")
    public CommonResult login(@RequestParam String username, @RequestParam String password) {
        return portalService.portalLogin(username,password);
    }

    @Operation(summary = "获取购物车列表")
    @GetMapping("/cartList")
    public CommonResult cartList() {
        return portalService.cartList();
    }
}
