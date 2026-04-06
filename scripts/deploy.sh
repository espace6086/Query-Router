#!/bin/bash

# Query-Router 微服务部署脚本
# 支持开发、测试、生产环境部署

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 显示帮助信息
show_help() {
    cat << EOF
Query-Router 微服务部署脚本

用法: $0 [选项] <环境>

环境:
  dev     开发环境 (本地部署)
  test    测试环境 (Docker部署)
  prod    生产环境 (Docker Compose)

选项:
  -h, --help          显示帮助信息
  -s, --service       指定服务 (intent|sql|sql-exec|all)
  -b, --build         强制重新构建镜像
  -d, --detach        后台运行
  -l, --logs          显示日志
  -c, --clean         清理容器和镜像
  --check             检查环境依赖

示例:
  $0 dev              # 开发环境部署
  $0 test -s intent   # 测试环境部署意图识别服务
  $0 prod -b -d       # 生产环境构建并后台运行
  $0 --check          # 检查环境依赖
EOF
}

# 检查环境依赖
check_dependencies() {
    log_info "检查环境依赖..."
    
    # 检查Python
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 未安装"
        exit 1
    fi
    
    # 检查Docker (如果需要)
    if [[ "$ENVIRONMENT" != "dev" ]]; then
        if ! command -v docker &> /dev/null; then
            log_error "Docker 未安装"
            exit 1
        fi
        
        if ! command -v docker-compose &> /dev/null; then
            log_error "Docker Compose 未安装"
            exit 1
        fi
    fi
    
    # 检查Ollama
    if ! curl -s http://localhost:11434/api/tags &> /dev/null; then
        log_warning "Ollama 服务未运行，请先启动 Ollama"
        log_info "启动命令: ollama serve"
    fi
    
    # 检查模型
    if curl -s http://localhost:11434/api/tags | grep -q "qwen3:8b"; then
        log_success "qwen3:8b 模型已安装"
    else
        log_warning "qwen3:8b 模型未安装"
        log_info "安装命令: ollama pull qwen3:8b"
    fi
    
    log_success "环境依赖检查完成"
}

# 开发环境部署
deploy_dev() {
    log_info "部署开发环境..."
    
    # 设置环境变量
    export PYTHONPATH="${PYTHONPATH}:$(pwd)"
    
    if [[ "$SERVICE" == "intent" || "$SERVICE" == "all" ]]; then
        log_info "启动意图识别服务..."
        cd services/intent-service
        python main.py &
        INTENT_PID=$!
        cd ../..
        log_success "意图识别服务已启动 (PID: $INTENT_PID)"
    fi
    
    if [[ "$SERVICE" == "sql" || "$SERVICE" == "all" ]]; then
        log_info "启动SQL生成服务..."
        cd services/sql-service
        python main.py &
        SQL_PID=$!
        cd ../..
        log_success "SQL生成服务已启动 (PID: $SQL_PID)"
    fi
    
    if [[ "$SERVICE" == "sql-exec" || "$SERVICE" == "all" ]]; then
        log_info "启动SQL执行服务..."
        cd services/sql-execution-service
        python main.py &
        SQL_EXEC_PID=$!
        cd ../..
        log_success "SQL执行服务已启动 (PID: $SQL_EXEC_PID)"
    fi
    
    # 等待服务启动
    sleep 3
    
    # 健康检查
    if [[ "$SERVICE" == "intent" || "$SERVICE" == "all" ]]; then
        if curl -s http://localhost:8002/health &> /dev/null; then
            log_success "意图识别服务健康检查通过"
        else
            log_error "意图识别服务健康检查失败"
        fi
    fi
    
    if [[ "$SERVICE" == "sql" || "$SERVICE" == "all" ]]; then
        if curl -s http://localhost:8004/health &> /dev/null; then
            log_success "SQL生成服务健康检查通过"
        else
            log_error "SQL生成服务健康检查失败"
        fi
    fi
    
    log_success "开发环境部署完成"
    
    # 保持服务运行
    if [[ "$DETACH" != "true" ]]; then
        log_info "按 Ctrl+C 停止服务"
        trap 'kill $INTENT_PID $SQL_PID 2>/dev/null; log_info "服务已停止"; exit 0' INT
        wait
    fi
}

# 测试环境部署
deploy_test() {
    log_info "部署测试环境..."
    
    if [[ "$SERVICE" == "intent" || "$SERVICE" == "all" ]]; then
        cd services/intent-service
        log_info "构建意图识别服务镜像..."
        docker build -t intent-service:test .
        
        if [[ "$DETACH" == "true" ]]; then
            log_info "启动意图识别服务容器..."
            docker run -d --name intent-service-test -p 8002:8002 intent-service:test
        else
            log_info "启动意图识别服务容器..."
            docker run --name intent-service-test -p 8002:8002 intent-service:test
        fi
        cd ../..
    fi
    
    if [[ "$SERVICE" == "sql" || "$SERVICE" == "all" ]]; then
        cd services/sql-service
        log_info "构建SQL生成服务镜像..."
        docker build -t sql-service:test .
        
        if [[ "$DETACH" == "true" ]]; then
            log_info "启动SQL生成服务容器..."
            docker run -d --name sql-service-test -p 8004:8004 sql-service:test
        else
            log_info "启动SQL生成服务容器..."
            docker run --name sql-service-test -p 8004:8004 sql-service:test
        fi
        cd ../..
    fi
    
    if [[ "$SERVICE" == "sql-exec" || "$SERVICE" == "all" ]]; then
        cd services/sql-execution-service
        log_info "构建SQL执行服务镜像..."
        docker build -t sql-execution-service:test .
        
        if [[ "$DETACH" == "true" ]]; then
            log_info "启动SQL执行服务容器..."
            docker run -d --name sql-execution-service-test -p 8006:8006 sql-execution-service:test
        else
            log_info "启动SQL执行服务容器..."
            docker run --name sql-execution-service-test -p 8006:8006 sql-execution-service:test
        fi
        cd ../..
    fi
    
    log_success "测试环境部署完成"
}

# 生产环境部署
deploy_prod() {
    log_info "部署生产环境..."
    
    if [[ "$SERVICE" == "intent" || "$SERVICE" == "all" ]]; then
        cd services/intent-service
        log_info "使用Docker Compose部署意图识别服务..."
        
        if [[ "$BUILD" == "true" ]]; then
            docker-compose build --no-cache
        fi
        
        if [[ "$DETACH" == "true" ]]; then
            docker-compose up -d
        else
            docker-compose up
        fi
        cd ../..
    fi
    
    if [[ "$SERVICE" == "sql" || "$SERVICE" == "all" ]]; then
        cd services/sql-service
        log_info "使用Docker Compose部署SQL生成服务..."
        
        if [[ "$BUILD" == "true" ]]; then
            docker-compose build --no-cache
        fi
        
        if [[ "$DETACH" == "true" ]]; then
            docker-compose up -d
        else
            docker-compose up
        fi
        cd ../..
    fi
    
    if [[ "$SERVICE" == "sql-exec" || "$SERVICE" == "all" ]]; then
        cd services/sql-execution-service
        log_info "使用Docker Compose部署SQL执行服务..."
        
        if [[ "$BUILD" == "true" ]]; then
            docker-compose build --no-cache
        fi
        
        if [[ "$DETACH" == "true" ]]; then
            docker-compose up -d
        else
            docker-compose up
        fi
        cd ../..
    fi
    
    log_success "生产环境部署完成"
}

# 清理资源
clean_resources() {
    log_info "清理Docker资源..."
    
    # 停止并删除容器
    docker stop intent-service-test sql-service-test 2>/dev/null || true
    docker rm intent-service-test sql-service-test 2>/dev/null || true
    
    # 删除镜像
    docker rmi intent-service:test sql-service:test 2>/dev/null || true
    
    # 清理Docker Compose资源
    cd services/intent-service && docker-compose down -v 2>/dev/null || true && cd ../..
    cd services/sql-service && docker-compose down -v 2>/dev/null || true && cd ../..
    
    log_success "资源清理完成"
}

# 显示日志
show_logs() {
    if [[ "$SERVICE" == "intent" || "$SERVICE" == "all" ]]; then
        log_info "意图识别服务日志:"
        if docker ps | grep -q intent-service; then
            docker logs -f intent-service-test 2>/dev/null || docker-compose -f services/intent-service/docker-compose.yml logs -f
        else
            log_warning "意图识别服务未运行"
        fi
    fi
    
    if [[ "$SERVICE" == "sql" || "$SERVICE" == "all" ]]; then
        log_info "SQL生成服务日志:"
        if docker ps | grep -q sql-service; then
            docker logs -f sql-service-test 2>/dev/null || docker-compose -f services/sql-service/docker-compose.yml logs -f
        else
            log_warning "SQL生成服务未运行"
        fi
    fi
}

# 默认参数
ENVIRONMENT=""
SERVICE="all"
BUILD="false"
DETACH="false"
LOGS="false"
CLEAN="false"
CHECK="false"

# 解析命令行参数
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -s|--service)
            SERVICE="$2"
            shift 2
            ;;
        -b|--build)
            BUILD="true"
            shift
            ;;
        -d|--detach)
            DETACH="true"
            shift
            ;;
        -l|--logs)
            LOGS="true"
            shift
            ;;
        -c|--clean)
            CLEAN="true"
            shift
            ;;
        --check)
            CHECK="true"
            shift
            ;;
        dev|test|prod)
            ENVIRONMENT="$1"
            shift
            ;;
        *)
            log_error "未知参数: $1"
            show_help
            exit 1
            ;;
    esac
done

# 验证环境参数
if [[ -z "$ENVIRONMENT" && "$CLEAN" != "true" && "$CHECK" != "true" && "$LOGS" != "true" ]]; then
    log_error "请指定部署环境 (dev|test|prod)"
    show_help
    exit 1
fi

# 验证服务参数
if [[ "$SERVICE" != "intent" && "$SERVICE" != "sql" && "$SERVICE" != "all" ]]; then
    log_error "无效的服务参数: $SERVICE"
    exit 1
fi

# 执行操作
if [[ "$CHECK" == "true" ]]; then
    check_dependencies
    exit 0
fi

if [[ "$CLEAN" == "true" ]]; then
    clean_resources
    exit 0
fi

if [[ "$LOGS" == "true" ]]; then
    show_logs
    exit 0
fi

# 检查依赖
check_dependencies

# 根据环境部署
case $ENVIRONMENT in
    dev)
        deploy_dev
        ;;
    test)
        deploy_test
        ;;
    prod)
        deploy_prod
        ;;
    *)
        log_error "未知环境: $ENVIRONMENT"
        exit 1
        ;;
esac

log_success "部署脚本执行完成"