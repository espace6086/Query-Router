#!/usr/bin/env python3
"""
创建干部信息表并导入数据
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

# 表结构定义
TABLES = {
    'cadre_import_baseinfo_gb': """
        CREATE TABLE IF NOT EXISTS public.cadre_import_baseinfo_gb (
            pk_cadrestable_base VARCHAR(100) PRIMARY KEY,
            name VARCHAR(100),
            gender VARCHAR(10),
            birthmonth VARCHAR(50),
            nation VARCHAR(50),
            nativeplace VARCHAR(200),
            birthplace VARCHAR(200),
            joinpartydate VARCHAR(50),
            joinworkdate VARCHAR(50),
            health VARCHAR(50),
            proftechjob VARCHAR(100),
            speciality TEXT,
            fulldayeducation VARCHAR(200),
            fulldayschoolmajor TEXT,
            workingeducation VARCHAR(200),
            workingschoolmajor TEXT,
            presentposition TEXT,
            proposedposition TEXT,
            proposedremovedposition TEXT,
            allresume TEXT,
            allrewardandpunishment TEXT,
            allannualassessment TEXT,
            proposedreason TEXT,
            reportingunit TEXT,
            approvalcomment TEXT,
            executivecomment TEXT,
            ts TIMESTAMP,
            pk_cadrestable VARCHAR(100),
            creationtime TIMESTAMP,
            reportingunit_date DATE,
            approvalcomment_date DATE,
            executivecomment_date DATE,
            preparer VARCHAR(100),
            approver VARCHAR(100),
            pk_psndoc VARCHAR(100),
            pk_group VARCHAR(100),
            pk_psnorg VARCHAR(100),
            pk_psnjob VARCHAR(100),
            begindate DATE,
            enddate DATE,
            recordnum INTEGER,
            xb VARCHAR(10),
            minzu VARCHAR(50),
            hyzk VARCHAR(50),
            brjg VARCHAR(200),
            guoji VARCHAR(50),
            csd VARCHAR(200),
            birthdate DATE,
            hkxz VARCHAR(50),
            zzmm VARCHAR(100),
            rdsj VARCHAR(50),
            zjxy VARCHAR(50),
            nld VARCHAR(50),
            nl NUMERIC(10,2),
            nlfd VARCHAR(50),
            jrbdwly VARCHAR(200),
            grsf VARCHAR(50),
            zgxlmc VARCHAR(200),
            zgxllb VARCHAR(100),
            zgxwlb VARCHAR(100),
            zgxlbyyx VARCHAR(200),
            zgxlbyzy VARCHAR(200),
            zgxlbyzylb VARCHAR(100),
            zgxlbysj DATE,
            qrzzgxllb VARCHAR(100),
            qrzzgxwlb VARCHAR(100),
            qrzzgxlbyyx VARCHAR(200),
            qrzzgxlbyzy VARCHAR(200),
            qrzzgxlbyzylb VARCHAR(100),
            qrzzgxlbysj DATE,
            zzzgxllb VARCHAR(100),
            zzzgxw VARCHAR(100),
            zzzgxlbyyx VARCHAR(200),
            zzzgxlbyzy VARCHAR(200),
            zzzgxlbyzylb VARCHAR(100),
            zzzgxlbysj DATE,
            rybm VARCHAR(100),
            rylb VARCHAR(100),
            rylbbm VARCHAR(100),
            gl NUMERIC(10,2),
            glqj VARCHAR(50),
            cjgzsj DATE,
            rzsj DATE,
            sl NUMERIC(10,2),
            slqj VARCHAR(50),
            ygzt VARCHAR(100),
            yjtxsj DATE,
            htksrq DATE,
            htjsrq DATE,
            rzlx VARCHAR(100),
            rzfs VARCHAR(100),
            rzyy VARCHAR(200),
            rzksrq DATE,
            rzjsrq DATE,
            gslx VARCHAR(100),
            gsxz VARCHAR(100),
            ejname VARCHAR(200),
            ejcode VARCHAR(100),
            sjname VARCHAR(200),
            sjcode VARCHAR(100),
            orgname VARCHAR(200),
            orgcode VARCHAR(100),
            yjbm VARCHAR(200),
            yjbmbm VARCHAR(100),
            rzbm VARCHAR(200),
            rzbmbm VARCHAR(100),
            gwxl VARCHAR(100),
            gwdj VARCHAR(100),
            rxgwdjsj DATE,
            xgwdjsc VARCHAR(50),
            yjjzgwbm VARCHAR(100),
            yjjzgw VARCHAR(200),
            ejjzgwbm VARCHAR(100),
            ejjzgw VARCHAR(200),
            sjjzgwbm VARCHAR(100),
            sjjzgw VARCHAR(200),
            sjjjizgwbm VARCHAR(100),
            sjjjizgw VARCHAR(200),
            ldzw VARCHAR(200),
            zwmc VARCHAR(200),
            zfz VARCHAR(50),
            zwzt VARCHAR(50),
            xzsj DATE,
            rxzsc VARCHAR(50),
            gwcj VARCHAR(100),
            rxgwcjsj DATE,
            yjgfsj DATE,
            rsanjzsj DATE,
            rsanjfsj DATE,
            rsijzsj DATE,
            rsijfsj DATE,
            jsdsjfljsc NUMERIC(10,2),
            jsdbcjsc NUMERIC(10,2),
            sijf_sijz NUMERIC(10,2),
            sijz_sanjf NUMERIC(10,2),
            sanjf_sanjz NUMERIC(10,2),
            gbgllx VARCHAR(100),
            kjxgb VARCHAR(10),
            bdwdwgldsjjl VARCHAR(10),
            sjzfyxnqgb VARCHAR(10),
            sjdwldbz VARCHAR(10),
            sjdwbzzz VARCHAR(10),
            sijdwldbz VARCHAR(10),
            sijdwbzzz VARCHAR(10),
            gbydlx VARCHAR(100),
            trfs VARCHAR(100),
            tclx VARCHAR(100),
            pjtzlx VARCHAR(100),
            dplx VARCHAR(100),
            sfydrzgb VARCHAR(10),
            sfycgf VARCHAR(10),
            xm VARCHAR(100),
            pk_org VARCHAR(100),
            pk_dept VARCHAR(100),
            gw VARCHAR(200),
            jsdsijzljsc NUMERIC(10,2),
            jsdsanjfljsc NUMERIC(10,2),
            jsdsanjzljsc NUMERIC(10,2),
            jsdejfljsc NUMERIC(10,2),
            jsdejzljsc NUMERIC(10,2),
            sanjz_ejf NUMERIC(10,2),
            ejf_ejz NUMERIC(10,2),
            nqgblx VARCHAR(100),
            yxnqgblx VARCHAR(100),
            ldbzlx VARCHAR(100),
            ldbzcylx VARCHAR(100),
            tblx VARCHAR(100),
            jjlx VARCHAR(100),
            gwdjtzlx VARCHAR(100),
            bmcj VARCHAR(100),
            pk_cadre_import_baseinfo_gb VARCHAR(100)
        )
    """,
    'cadre_import_annualassesment_gb': """
        CREATE TABLE IF NOT EXISTS public.cadre_import_annualassesment_gb (
            pk_psndoc_sub VARCHAR(100) PRIMARY KEY,
            occurredtime VARCHAR(50),
            kh_content VARCHAR(200),
            recordnum INTEGER,
            pk_cadrestable_base VARCHAR(100),
            ts TIMESTAMP,
            creationtime TIMESTAMP,
            pk_psndoc VARCHAR(100)
        )
    """,
    'cadre_import_family_gb': """
        CREATE TABLE IF NOT EXISTS public.cadre_import_family_gb (
            pk_psndoc_sub VARCHAR(100) PRIMARY KEY,
            appellation VARCHAR(50),
            name VARCHAR(100),
            age VARCHAR(50),
            politicalstatus VARCHAR(100),
            workingunitjob TEXT,
            recordnum INTEGER,
            pk_cadrestable_base VARCHAR(100),
            ts TIMESTAMP,
            creationtime TIMESTAMP,
            pk_psndoc VARCHAR(100),
            idnum VARCHAR(50),
            js_birthdate DATE,
            status VARCHAR(50)
        )
    """,
    'cadre_import_resumeinfo_gb': """
        CREATE TABLE IF NOT EXISTS public.cadre_import_resumeinfo_gb (
            pk_psndoc_sub VARCHAR(100) PRIMARY KEY,
            startdate VARCHAR(50),
            enddate VARCHAR(50),
            content TEXT,
            recordnum INTEGER,
            pk_cadrestable_base VARCHAR(100),
            ts TIMESTAMP,
            creationtime TIMESTAMP,
            pk_psndoc VARCHAR(100)
        )
    """,
    'cadre_import_rewardpunishment_gb': """
        CREATE TABLE IF NOT EXISTS public.cadre_import_rewardpunishment_gb (
            pk_psndoc_sub VARCHAR(100) PRIMARY KEY,
            occurredtime VARCHAR(50),
            content TEXT,
            recordnum INTEGER,
            pk_cadrestable_base VARCHAR(100),
            ts TIMESTAMP,
            creationtime TIMESTAMP,
            pk_psndoc VARCHAR(100),
            rewardpunishmenttype VARCHAR(50)
        )
    """
}

# SQL 文件列表
SQL_FILES = [
    ('cadre_import_baseinfo_gb_202603111731.sql', 'cadre_import_baseinfo_gb'),
    ('cadre_import_annualassesment_gb_202603111730.sql', 'cadre_import_annualassesment_gb'),
    ('cadre_import_family_gb_202603111731.sql', 'cadre_import_family_gb'),
    ('cadre_import_resumeinfo_gb_202603111731.sql', 'cadre_import_resumeinfo_gb'),
    ('cadre_import_rewardpunishment_gb_202603111731.sql', 'cadre_import_rewardpunishment_gb')
]


def create_tables(cursor):
    """创建表"""
    print("\n📋 创建表结构...")
    for table_name, create_sql in TABLES.items():
        try:
            cursor.execute(create_sql)
            print(f"   ✅ 创建表: {table_name}")
        except Exception as e:
            print(f"   ⚠️  创建表 {table_name} 时出错: {e}")
    cursor.connection.commit()
    print("   ✅ 所有表创建完成")


def import_sql_file(cursor, filepath, tablename):
    """导入 SQL 文件"""
    print(f"\n📄 导入: {tablename}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 按 INSERT 语句分割
    statements = []
    current = ""
    paren_count = 0
    
    for char in content:
        current += char
        if char == '(':
            paren_count += 1
        elif char == ')':
            paren_count -= 1
        elif char == ';' and paren_count == 0:
            stmt = current.strip()
            if stmt and stmt.upper().startswith('INSERT'):
                statements.append(stmt)
            current = ""
    
    # 执行语句
    success = 0
    error = 0
    
    for i, stmt in enumerate(statements):
        if not stmt.strip():
            continue
        try:
            cursor.execute(stmt)
            success += 1
            if success % 50 == 0:
                cursor.connection.commit()
                print(f"   已导入 {success} 条...")
        except Exception as e:
            error += 1
            if error <= 2:
                print(f"   ⚠️  错误: {str(e)[:80]}")
    
    cursor.connection.commit()
    print(f"   ✅ 完成: {success} 条成功, {error} 条失败")
    return success, error


def main():
    scripts_dir = Path(__file__).parent.parent / 'scripts'
    
    print("=" * 70)
    print("🗄️  干部信息表创建与数据导入")
    print("=" * 70)
    
    # 连接数据库
    print(f"\n🔌 连接数据库...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("   ✅ 连接成功!")
    except Exception as e:
        print(f"   ❌ 连接失败: {e}")
        return
    
    try:
        # 创建表
        create_tables(cursor)
        
        # 导入数据
        total_success = 0
        total_error = 0
        
        for sql_file, table_name in SQL_FILES:
            filepath = scripts_dir / sql_file
            if not filepath.exists():
                print(f"\n⚠️  文件不存在: {sql_file}")
                continue
            
            success, error = import_sql_file(cursor, filepath, table_name)
            total_success += success
            total_error += error
        
        # 统计
        print("\n" + "=" * 70)
        print("📊 导入统计")
        print("=" * 70)
        print(f"   总成功: {total_success} 条")
        print(f"   总失败: {total_error} 条")
        print(f"   表数量: {len(SQL_FILES)}")
        
        # 验证数据
        print("\n📋 数据验证")
        print("-" * 70)
        for table_name in TABLES.keys():
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            print(f"   {table_name}: {count} 条记录")
        
        print("=" * 70)
        
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
