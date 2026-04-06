#!/usr/bin/env python3
"""
修正表结构并重新导入干部信息数据
"""

import psycopg2
from pathlib import Path

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'postgres',
    'user': 'postgres',
    'password': 'postgres'
}


def drop_and_create_tables(cursor):
    """删除旧表并创建新表"""
    tables = [
        'cadre_import_baseinfo_gb',
        'cadre_import_annualassesment_gb',
        'cadre_import_family_gb',
        'cadre_import_resumeinfo_gb',
        'cadre_import_rewardpunishment_gb'
    ]
    
    print("\n🗑️  删除旧表...")
    for table in tables:
        cursor.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
        print(f"   删除: {table}")
    
    print("\n📋 创建新表...")
    
    # 基本信息表
    cursor.execute("""
        CREATE TABLE cadre_import_baseinfo_gb (
            pk_cadrestable_base VARCHAR(100) PRIMARY KEY,
            name VARCHAR(100),
            gender VARCHAR(10),
            birthmonth VARCHAR(100),
            nation VARCHAR(50),
            nativeplace TEXT,
            birthplace TEXT,
            joinpartydate VARCHAR(100),
            joinworkdate VARCHAR(100),
            health VARCHAR(50),
            proftechjob VARCHAR(100),
            speciality TEXT,
            fulldayeducation TEXT,
            fulldayschoolmajor TEXT,
            workingeducation TEXT,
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
            ts VARCHAR(50),
            pk_cadrestable VARCHAR(100),
            creationtime VARCHAR(50),
            reportingunit_date VARCHAR(50),
            approvalcomment_date VARCHAR(50),
            executivecomment_date VARCHAR(50),
            preparer VARCHAR(100),
            approver VARCHAR(100),
            pk_psndoc VARCHAR(100),
            pk_group VARCHAR(100),
            pk_psnorg VARCHAR(100),
            pk_psnjob VARCHAR(100),
            begindate VARCHAR(50),
            enddate VARCHAR(50),
            recordnum INTEGER,
            xb VARCHAR(10),
            minzu VARCHAR(50),
            hyzk VARCHAR(50),
            brjg TEXT,
            guoji VARCHAR(50),
            csd TEXT,
            birthdate VARCHAR(50),
            hkxz VARCHAR(50),
            zzmm VARCHAR(100),
            rdsj VARCHAR(100),
            zjxy VARCHAR(100),
            nld VARCHAR(50),
            nl VARCHAR(100),
            nlfd VARCHAR(50),
            jrbdwly TEXT,
            grsf VARCHAR(100),
            zgxlmc TEXT,
            zgxllb VARCHAR(200),
            zgxwlb VARCHAR(200),
            zgxlbyyx TEXT,
            zgxlbyzy TEXT,
            zgxlbyzylb VARCHAR(200),
            zgxlbysj VARCHAR(50),
            qrzzgxllb VARCHAR(200),
            qrzzgxwlb VARCHAR(200),
            qrzzgxlbyyx TEXT,
            qrzzgxlbyzy TEXT,
            qrzzgxlbyzylb VARCHAR(200),
            qrzzgxlbysj VARCHAR(50),
            zzzgxllb VARCHAR(200),
            zzzgxw VARCHAR(200),
            zzzgxlbyyx TEXT,
            zzzgxlbyzy TEXT,
            zzzgxlbyzylb VARCHAR(200),
            zzzgxlbysj VARCHAR(50),
            rybm VARCHAR(200),
            rylb VARCHAR(200),
            rylbbm VARCHAR(200),
            gl VARCHAR(50),
            glqj VARCHAR(100),
            cjgzsj VARCHAR(50),
            rzsj VARCHAR(50),
            sl VARCHAR(50),
            slqj VARCHAR(100),
            ygzt VARCHAR(200),
            yjtxsj VARCHAR(50),
            htksrq VARCHAR(50),
            htjsrq VARCHAR(50),
            rzlx VARCHAR(200),
            rzfs VARCHAR(200),
            rzyy TEXT,
            rzksrq VARCHAR(50),
            rzjsrq VARCHAR(50),
            gslx VARCHAR(200),
            gsxz VARCHAR(200),
            ejname TEXT,
            ejcode VARCHAR(200),
            sjname TEXT,
            sjcode VARCHAR(200),
            orgname TEXT,
            orgcode VARCHAR(200),
            yjbm TEXT,
            yjbmbm VARCHAR(200),
            rzbm TEXT,
            rzbmbm VARCHAR(200),
            gwxl VARCHAR(200),
            gwdj VARCHAR(200),
            rxgwdjsj VARCHAR(50),
            xgwdjsc VARCHAR(100),
            yjjzgwbm VARCHAR(200),
            yjjzgw TEXT,
            ejjzgwbm VARCHAR(200),
            ejjzgw TEXT,
            sjjzgwbm VARCHAR(200),
            sjjzgw TEXT,
            sjjjizgwbm VARCHAR(200),
            sjjjizgw TEXT,
            ldzw TEXT,
            zwmc TEXT,
            zfz VARCHAR(50),
            zwzt VARCHAR(50),
            xzsj VARCHAR(50),
            rxzsc VARCHAR(100),
            gwcj VARCHAR(200),
            rxgwcjsj VARCHAR(50),
            yjgfsj VARCHAR(50),
            rsanjzsj VARCHAR(50),
            rsanjfsj VARCHAR(50),
            rsijzsj VARCHAR(50),
            rsijfsj VARCHAR(50),
            jsdsjfljsc VARCHAR(50),
            jsdbcjsc VARCHAR(50),
            sijf_sijz VARCHAR(50),
            sijz_sanjf VARCHAR(50),
            sanjf_sanjz VARCHAR(50),
            gbgllx VARCHAR(200),
            kjxgb VARCHAR(50),
            bdwdwgldsjjl VARCHAR(50),
            sjzfyxnqgb VARCHAR(50),
            sjdwldbz VARCHAR(50),
            sjdwbzzz VARCHAR(50),
            sijdwldbz VARCHAR(50),
            sijdwbzzz VARCHAR(50),
            gbydlx VARCHAR(200),
            trfs VARCHAR(200),
            tclx VARCHAR(200),
            pjtzlx VARCHAR(200),
            dplx VARCHAR(200),
            sfydrzgb VARCHAR(50),
            sfycgf VARCHAR(50),
            xm VARCHAR(100),
            pk_org VARCHAR(200),
            pk_dept VARCHAR(200),
            gw TEXT,
            jsdsijzljsc VARCHAR(50),
            jsdsanjfljsc VARCHAR(50),
            jsdsanjzljsc VARCHAR(50),
            jsdejfljsc VARCHAR(50),
            jsdejzljsc VARCHAR(50),
            sanjz_ejf VARCHAR(50),
            ejf_ejz VARCHAR(50),
            nqgblx VARCHAR(200),
            yxnqgblx VARCHAR(200),
            ldbzlx VARCHAR(200),
            ldbzcylx VARCHAR(200),
            tblx VARCHAR(200),
            jjlx VARCHAR(200),
            gwdjtzlx VARCHAR(200),
            bmcj VARCHAR(200),
            pk_cadre_import_baseinfo_gb VARCHAR(200)
        )
    """)
    print("   ✅ cadre_import_baseinfo_gb")
    
    # 年度考核表
    cursor.execute("""
        CREATE TABLE cadre_import_annualassesment_gb (
            pk_psndoc_sub VARCHAR(100) PRIMARY KEY,
            occurredtime VARCHAR(50),
            kh_content VARCHAR(200),
            recordnum INTEGER,
            pk_cadrestable_base VARCHAR(100),
            ts VARCHAR(50),
            creationtime VARCHAR(50),
            pk_psndoc VARCHAR(100)
        )
    """)
    print("   ✅ cadre_import_annualassesment_gb")
    
    # 家庭成员表
    cursor.execute("""
        CREATE TABLE cadre_import_family_gb (
            pk_psndoc_sub VARCHAR(100) PRIMARY KEY,
            appellation VARCHAR(50),
            name VARCHAR(100),
            age VARCHAR(50),
            politicalstatus VARCHAR(200),
            workingunitjob TEXT,
            recordnum INTEGER,
            pk_cadrestable_base VARCHAR(100),
            ts VARCHAR(50),
            creationtime VARCHAR(50),
            pk_psndoc VARCHAR(100),
            idnum VARCHAR(50),
            js_birthdate VARCHAR(50),
            status VARCHAR(50)
        )
    """)
    print("   ✅ cadre_import_family_gb")
    
    # 履历信息表
    cursor.execute("""
        CREATE TABLE cadre_import_resumeinfo_gb (
            pk_psndoc_sub VARCHAR(100) PRIMARY KEY,
            starttime VARCHAR(50),
            endtime VARCHAR(50),
            jl_content TEXT,
            recordnum INTEGER,
            pk_cadrestable_base VARCHAR(100),
            ts VARCHAR(50),
            creationtime VARCHAR(50),
            modifiedtime VARCHAR(50),
            creator VARCHAR(100),
            labels VARCHAR(200),
            modifier VARCHAR(100),
            pk_psndoc VARCHAR(100),
            rzys VARCHAR(50),
            lastflag VARCHAR(10),
            hwrz VARCHAR(10),
            starttime_gb VARCHAR(50),
            endtime_gb VARCHAR(50)
        )
    """)
    print("   ✅ cadre_import_resumeinfo_gb")
    
    # 奖惩信息表
    cursor.execute("""
        CREATE TABLE cadre_import_rewardpunishment_gb (
            pk_psndoc_sub VARCHAR(100) PRIMARY KEY,
            occurredtime VARCHAR(50),
            jc_content TEXT,
            recordnum INTEGER,
            pk_cadrestable_base VARCHAR(100),
            ts VARCHAR(50),
            creationtime VARCHAR(50),
            pk_psndoc VARCHAR(100)
        )
    """)
    print("   ✅ cadre_import_rewardpunishment_gb")
    
    cursor.connection.commit()


def import_sql_file(cursor, filepath, tablename):
    """导入 SQL 文件"""
    print(f"\n📄 导入: {tablename}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取 INSERT 语句
    statements = []
    current = ""
    in_insert = False
    paren_depth = 0
    
    for char in content:
        current += char
        
        if current.strip().upper().startswith('INSERT'):
            in_insert = True
        
        if in_insert:
            if char == '(':
                paren_depth += 1
            elif char == ')':
                paren_depth -= 1
            elif char == ';' and paren_depth == 0:
                stmt = current.strip()
                if stmt:
                    statements.append(stmt)
                current = ""
                in_insert = False
    
    # 执行语句
    success = 0
    error = 0
    batch = []
    
    for stmt in statements:
        if not stmt.strip():
            continue
        try:
            cursor.execute(stmt)
            success += 1
            
            # 每 100 条提交一次
            if success % 100 == 0:
                cursor.connection.commit()
                print(f"   已导入 {success} 条...")
                
        except Exception as e:
            error += 1
            if error <= 2:
                print(f"   ⚠️  错误: {str(e)[:100]}")
    
    cursor.connection.commit()
    print(f"   ✅ 完成: {success} 条成功, {error} 条失败")
    return success, error


def main():
    scripts_dir = Path(__file__).parent.parent / 'scripts'
    
    sql_files = [
        ('cadre_import_baseinfo_gb_202603111731.sql', 'cadre_import_baseinfo_gb'),
        ('cadre_import_annualassesment_gb_202603111730.sql', 'cadre_import_annualassesment_gb'),
        ('cadre_import_family_gb_202603111731.sql', 'cadre_import_family_gb'),
        ('cadre_import_resumeinfo_gb_202603111731.sql', 'cadre_import_resumeinfo_gb'),
        ('cadre_import_rewardpunishment_gb_202603111731.sql', 'cadre_import_rewardpunishment_gb')
    ]
    
    print("=" * 70)
    print("🗄️  修正并重新导入干部信息数据")
    print("=" * 70)
    
    # 连接数据库
    print(f"\n🔌 连接数据库...")
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    print("   ✅ 连接成功!")
    
    try:
        # 删除旧表并创建新表
        drop_and_create_tables(cursor)
        
        # 导入数据
        total_success = 0
        total_error = 0
        
        for sql_file, table_name in sql_files:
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
        
        # 验证数据
        print("\n📋 数据验证")
        print("-" * 70)
        for _, table_name in sql_files:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            print(f"   {table_name}: {count} 条记录")
        
        print("=" * 70)
        
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
