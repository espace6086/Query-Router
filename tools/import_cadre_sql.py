#!/usr/bin/env python3
"""
导入干部信息 SQL 文件到 PostgreSQL 数据库
"""

import psycopg2
import os
import sys
from pathlib import Path

# 数据库连接配置
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'postgres',
    'user': 'postgres',
    'password': 'postgres'
}

# SQL 文件列表
SQL_FILES = [
    'cadre_import_baseinfo_gb_202603111731.sql',
    'cadre_import_annualassesment_gb_202603111730.sql',
    'cadre_import_family_gb_202603111731.sql',
    'cadre_import_resumeinfo_gb_202603111731.sql',
    'cadre_import_rewardpunishment_gb_202603111731.sql'
]


def get_table_name_from_file(filename):
    """从文件名提取表名"""
    # 去掉时间戳后缀
    if '_2026' in filename:
        table_name = filename.split('_2026')[0]
    else:
        table_name = filename.replace('.sql', '')
    return table_name


def execute_sql_file(cursor, filepath, tablename):
    """执行 SQL 文件"""
    print(f"\n📄 正在导入: {tablename}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 分割成单独的 INSERT 语句
    # 按分号分割，但保留在 VALUES 中的分号
    statements = []
    current_stmt = ""
    in_values = False
    
    for line in content.split('\n'):
        line = line.strip()
        if not line or line.startswith('--'):
            continue
        
        # 检测是否在 VALUES 块中
        if 'VALUES' in line.upper():
            in_values = True
        
        current_stmt += line + " "
        
        # 如果遇到分号且在 VALUES 块外，或者是 VALUES 块的结束
        if ';' in line:
            if in_values and ');' in line:
                statements.append(current_stmt.strip())
                current_stmt = ""
                in_values = False
            elif not in_values:
                statements.append(current_stmt.strip())
                current_stmt = ""
    
    # 执行所有语句
    success_count = 0
    error_count = 0
    
    for i, stmt in enumerate(statements):
        if not stmt.strip():
            continue
        
        try:
            cursor.execute(stmt)
            success_count += 1
            
            # 每 100 条语句提交一次
            if success_count % 100 == 0:
                cursor.connection.commit()
                print(f"   已导入 {success_count} 条记录...")
                
        except Exception as e:
            error_count += 1
            if error_count <= 3:  # 只显示前3个错误
                print(f"   ⚠️  错误: {str(e)[:100]}")
    
    # 最终提交
    cursor.connection.commit()
    
    print(f"   ✅ 导入完成: {success_count} 条成功, {error_count} 条失败")
    return success_count, error_count


def import_all_sql():
    """导入所有 SQL 文件"""
    scripts_dir = Path(__file__).parent.parent / 'scripts'
    
    print("=" * 70)
    print("🗄️  干部信息 SQL 导入工具")
    print("=" * 70)
    print(f"\n📊 数据库配置:")
    print(f"   主机: {DB_CONFIG['host']}")
    print(f"   端口: {DB_CONFIG['port']}")
    print(f"   数据库: {DB_CONFIG['database']}")
    print(f"   用户: {DB_CONFIG['user']}")
    
    # 连接数据库
    print(f"\n🔌 连接数据库...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("   ✅ 连接成功!")
    except Exception as e:
        print(f"   ❌ 连接失败: {e}")
        return
    
    # 导入每个 SQL 文件
    total_success = 0
    total_error = 0
    
    for sql_file in SQL_FILES:
        filepath = scripts_dir / sql_file
        
        if not filepath.exists():
            print(f"\n⚠️  文件不存在: {sql_file}")
            continue
        
        table_name = get_table_name_from_file(sql_file)
        
        try:
            success, error = execute_sql_file(cursor, filepath, table_name)
            total_success += success
            total_error += error
        except Exception as e:
            print(f"   ❌ 导入失败: {e}")
    
    # 关闭连接
    cursor.close()
    conn.close()
    
    print("\n" + "=" * 70)
    print("📈 导入统计")
    print("=" * 70)
    print(f"   总成功: {total_success} 条")
    print(f"   总失败: {total_error} 条")
    print(f"   文件数: {len(SQL_FILES)}")
    print("=" * 70)


if __name__ == "__main__":
    import_all_sql()
