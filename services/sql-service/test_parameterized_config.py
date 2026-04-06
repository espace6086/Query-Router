#!/usr/bin/env python3
"""
参数化配置测试脚本
测试SQL生成器的各种配置方式
"""

import os
import json
import http.client
import time
from sql_generator_server import SQLGenerator


def test_parameterized_config():
    """测试参数化配置"""
    print("🧪 SQL生成器参数化配置测试")
    print("=" * 60)
    
    # 测试1: 默认配置
    print("\n1. 📋 测试默认配置")
    try:
        generator = SQLGenerator()
        print("✅ 默认配置初始化成功")
        print(f"   Ollama地址: {generator.base_url}")
        print(f"   模型: {generator.model}")
        print(f"   配置文件: {generator.config_path}")
        print(f"   超时时间: {generator.timeout}s")
        print(f"   最大令牌: {generator.max_tokens}")
        print(f"   温度: {generator.temperature}")
        print(f"   top_p: {generator.top_p}")
    except Exception as e:
        print(f"❌ 默认配置初始化失败: {str(e)}")
        return
    
    # 测试2: 环境变量配置
    print("\n2. 🌍 测试环境变量配置")
    
    # 设置环境变量
    env_vars = {
        'OLLAMA_BASE_URL': 'custom-ollama:11434',
        'OLLAMA_MODEL': 'custom-model',
        'SQL_CONFIG_PATH': 'custom_config.json',
        'OLLAMA_TIMEOUT': '60',
        'OLLAMA_MAX_TOKENS': '1000',
        'OLLAMA_TEMPERATURE': '0.5',
        'OLLAMA_TOP_P': '0.8'
    }
    
    # 备份原始环境变量
    original_env = {}
    for key, value in env_vars.items():
        original_env[key] = os.getenv(key)
        os.environ[key] = value
    
    try:
        generator = SQLGenerator()
        print("✅ 环境变量配置初始化成功")
        print(f"   Ollama地址: {generator.base_url}")
        print(f"   模型: {generator.model}")
        print(f"   配置文件: {generator.config_path}")
        print(f"   超时时间: {generator.timeout}s")
        print(f"   最大令牌: {generator.max_tokens}")
        print(f"   温度: {generator.temperature}")
        print(f"   top_p: {generator.top_p}")
    except Exception as e:
        print(f"❌ 环境变量配置初始化失败: {str(e)}")
    finally:
        # 恢复原始环境变量
        for key, original_value in original_env.items():
            if original_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = original_value
    
    # 测试3: 直接参数配置
    print("\n3. 🔧 测试直接参数配置")
    try:
        generator = SQLGenerator(
            base_url='direct-ollama:11434',
            model='direct-model',
            config_path='direct_config.json',
            timeout=45,
            max_tokens=800,
            temperature=0.3,
            top_p=0.7
        )
        print("✅ 直接参数配置初始化成功")
        print(f"   Ollama地址: {generator.base_url}")
        print(f"   模型: {generator.model}")
        print(f"   配置文件: {generator.config_path}")
        print(f"   超时时间: {generator.timeout}s")
        print(f"   最大令牌: {generator.max_tokens}")
        print(f"   温度: {generator.temperature}")
        print(f"   top_p: {generator.top_p}")
    except Exception as e:
        print(f"❌ 直接参数配置初始化失败: {str(e)}")
    
    # 测试4: 参数优先级
    print("\n4. 🏆 测试参数优先级 (直接参数 > 环境变量 > 默认值)")
    
    # 设置环境变量
    os.environ['OLLAMA_BASE_URL'] = 'env-ollama:11434'
    os.environ['OLLAMA_MODEL'] = 'env-model'
    
    try:
        # 直接传入参数应该覆盖环境变量
        generator = SQLGenerator(
            base_url='direct-override:11434',
            model='direct-override-model'
        )
        
        print("✅ 参数优先级测试成功")
        print(f"   Ollama地址: {generator.base_url} (应该是direct-override:11434)")
        print(f"   模型: {generator.model} (应该是direct-override-model)")
        
        # 验证优先级
        assert generator.base_url == 'direct-override:11434', "直接参数应该覆盖环境变量"
        assert generator.model == 'direct-override-model', "直接参数应该覆盖环境变量"
        print("   ✅ 优先级验证通过")
        
    except Exception as e:
        print(f"❌ 参数优先级测试失败: {str(e)}")
    finally:
        # 清理环境变量
        os.environ.pop('OLLAMA_BASE_URL', None)
        os.environ.pop('OLLAMA_MODEL', None)
    
    # 测试5: 参数验证
    print("\n5. 🔍 测试参数验证")
    
    # 测试无效参数
    invalid_params = [
        {'timeout': -1, 'desc': '负数超时时间'},
        {'max_tokens': 0, 'desc': '零最大令牌数'},
        {'temperature': 3, 'desc': '超出范围的温度参数'},
        {'top_p': 1.5, 'desc': '超出范围的top_p参数'},
        {'base_url': '', 'desc': '空的Ollama地址'},
        {'model': '', 'desc': '空的模型名称'},
        {'config_path': '', 'desc': '空的配置文件路径'}
    ]
    
    for params in invalid_params:
        try:
            generator = SQLGenerator(**params)
            print(f"   ❌ {params['desc']} - 应该失败但成功了")
        except ValueError as e:
            print(f"   ✅ {params['desc']} - 正确拒绝: {str(e)}")
        except Exception as e:
            print(f"   ⚠️ {params['desc']} - 意外错误: {str(e)}")
    
    # 测试6: 实际SQL生成测试
    print("\n6. 🚀 测试实际SQL生成")
    
    # 启动一个测试服务
    try:
        generator = SQLGenerator(timeout=10, max_tokens=200)
        
        # 测试连接
        if generator._check_connection():
            print("✅ Ollama连接正常")
            
            # 测试SQL生成
            result = generator.generate_sql("查询所有用户")
            if result.get("success"):
                sql_result = result.get("result", {})
                print("✅ SQL生成成功")
                print(f"   SQL: {sql_result.get('sql', '')}")
                print(f"   处理时间: {result.get('processing_time', 0):.2f}s")
            else:
                print(f"❌ SQL生成失败: {result.get('error_message', '')}")
        else:
            print("⚠️ Ollama连接失败，跳过SQL生成测试")
            
    except Exception as e:
        print(f"❌ 实际测试失败: {str(e)}")
    
    print("\n" + "=" * 60)
    print("🎉 参数化配置测试完成！")


if __name__ == "__main__":
    test_parameterized_config()