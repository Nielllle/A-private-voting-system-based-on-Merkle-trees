#!/bin/bash

# Скрипт для настройки системы приватного голосования
# Автор: Система голосования
# Версия: 1.0.0

set -e

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Функция для вывода сообщений
print_message() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================${NC}"
}

# Проверка операционной системы
check_os() {
    print_header "Проверка операционной системы"
    
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        print_message "Обнаружена Linux система"
        OS="linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        print_message "Обнаружена macOS система"
        OS="macos"
    elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "cygwin" ]]; then
        print_message "Обнаружена Windows система"
        OS="windows"
    else
        print_error "Неподдерживаемая операционная система: $OSTYPE"
        exit 1
    fi
}

# Проверка зависимостей
check_dependencies() {
    print_header "Проверка зависимостей"
    
    # Проверка Python
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
        print_message "Python $PYTHON_VERSION найден"
    else
        print_error "Python 3 не найден. Пожалуйста, установите Python 3.9 или выше."
        exit 1
    fi
    
    # Проверка pip
    if command -v pip3 &> /dev/null; then
        print_message "pip3 найден"
    else
        print_error "pip3 не найден. Пожалуйста, установите pip."
        exit 1
    fi
    
    # Проверка Node.js
    if command -v node &> /dev/null; then
        NODE_VERSION=$(node --version)
        print_message "Node.js $NODE_VERSION найден"
    else
        print_error "Node.js не найден. Пожалуйста, установите Node.js 16 или выше."
        exit 1
    fi
    
    # Проверка npm
    if command -v npm &> /dev/null; then
        NPM_VERSION=$(npm --version)
        print_message "npm $NPM_VERSION найден"
    else
        print_error "npm не найден. Пожалуйста, установите npm."
        exit 1
    fi
    
    # Проверка Docker
    if command -v docker &> /dev/null; then
        DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
        print_message "Docker $DOCKER_VERSION найден"
    else
        print_error "Docker не найден. Пожалуйста, установите Docker."
        exit 1
    fi
    
    # Проверка Docker Compose
    if command -v docker-compose &> /dev/null; then
        COMPOSE_VERSION=$(docker-compose --version | cut -d' ' -f3 | cut -d',' -f1)
        print_message "Docker Compose $COMPOSE_VERSION найден"
    else
        print_error "Docker Compose не найден. Пожалуйста, установите Docker Compose."
        exit 1
    fi
    
    # Проверка Git
    if command -v git &> /dev/null; then
        GIT_VERSION=$(git --version | cut -d' ' -f3)
        print_message "Git $GIT_VERSION найден"
    else
        print_error "Git не найден. Пожалуйста, установите Git."
        exit 1
    fi
}

# Создание виртуального окружения Python
setup_python_env() {
    print_header "Настройка Python окружения"
    
    if [ ! -d "venv" ]; then
        print_message "Создание виртуального окружения..."
        python3 -m venv venv
    else
        print_message "Виртуальное окружение уже существует"
    fi
    
    print_message "Активация виртуального окружения..."
    source venv/bin/activate
    
    print_message "Обновление pip..."
    pip install --upgrade pip
    
    print_message "Установка зависимостей Python..."
    pip install -r requirements.txt
}

# Настройка Node.js окружения
setup_node_env() {
    print_header "Настройка Node.js окружения"
    
    cd frontend
    
    if [ ! -d "node_modules" ]; then
        print_message "Установка зависимостей Node.js..."
        npm install
    else
        print_message "Зависимости Node.js уже установлены"
    fi
    
    cd ..
}

# Создание директорий
create_directories() {
    print_header "Создание необходимых директорий"
    
    directories=(
        "logs"
        "uploads"
        "temp"
        "backend/logs"
        "frontend/build"
        "monitoring/logs"
        "monitoring/grafana/dashboards"
        "monitoring/grafana/datasources"
        "monitoring/logstash/pipeline"
        "nginx/ssl"
        "security/keys"
        "security/audits"
    )
    
    for dir in "${directories[@]}"; do
        if [ ! -d "$dir" ]; then
            print_message "Создание директории: $dir"
            mkdir -p "$dir"
        else
            print_message "Директория уже существует: $dir"
        fi
    done
}

# Создание конфигурационных файлов
create_config_files() {
    print_header "Создание конфигурационных файлов"
    
    # .env файл для backend
    if [ ! -f "backend/.env" ]; then
        print_message "Создание .env файла для backend..."
        cat > backend/.env << EOF
# Основные настройки
APP_NAME=Приватная система голосования
VERSION=1.0.0
DEBUG=True

# Сервер
HOST=0.0.0.0
PORT=8000

# База данных
DATABASE_URL=postgresql://voting_user:voting_password@localhost:5432/voting_db
REDIS_URL=redis://localhost:6379

# Безопасность
SECRET_KEY=$(openssl rand -hex 32)
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS
ALLOWED_ORIGINS=["http://localhost:3000", "http://localhost:8080"]

# Blockchain
ETHEREUM_RPC_URL=http://localhost:8545
CONTRACT_ADDRESS=
PRIVATE_KEY=

# Логирование
LOG_LEVEL=INFO
LOG_FILE=logs/voting.log
EOF
    else
        print_message ".env файл для backend уже существует"
    fi
    
    # .env файл для frontend
    if [ ! -f "frontend/.env" ]; then
        print_message "Создание .env файла для frontend..."
        cat > frontend/.env << EOF
REACT_APP_API_URL=http://localhost:8000
REACT_APP_BLOCKCHAIN_RPC=http://localhost:8545
REACT_APP_CONTRACT_ADDRESS=
EOF
    else
        print_message ".env файл для frontend уже существует"
    fi
}

# Создание SSL сертификатов для разработки
create_ssl_certificates() {
    print_header "Создание SSL сертификатов для разработки"
    
    if [ ! -f "nginx/ssl/server.crt" ] || [ ! -f "nginx/ssl/server.key" ]; then
        print_message "Генерация самоподписанных SSL сертификатов..."
        
        openssl req -x509 -newkey rsa:4096 -keyout nginx/ssl/server.key \
            -out nginx/ssl/server.crt -days 365 -nodes \
            -subj "/C=RU/ST=Moscow/L=Moscow/O=Voting/OU=IT/CN=localhost"
        
        print_message "SSL сертификаты созданы"
    else
        print_message "SSL сертификаты уже существуют"
    fi
}

# Настройка базы данных
setup_database() {
    print_header "Настройка базы данных"
    
    print_message "Запуск контейнеров базы данных..."
    docker-compose up -d postgres redis
    
    print_message "Ожидание запуска PostgreSQL..."
    sleep 10
    
    print_message "Применение миграций..."
    cd backend
    source ../venv/bin/activate
    alembic upgrade head
    cd ..
}

# Запуск тестов
run_tests() {
    print_header "Запуск тестов"
    
    cd backend
    source ../venv/bin/activate
    
    print_message "Запуск unit тестов..."
    pytest tests/unit/ -v
    
    print_message "Запуск интеграционных тестов..."
    pytest tests/integration/ -v
    
    cd ..
}

# Создание systemd сервисов (только для Linux)
create_systemd_services() {
    if [[ "$OS" == "linux" ]]; then
        print_header "Создание systemd сервисов"
        
        # Сервис для backend
        sudo tee /etc/systemd/system/voting-backend.service > /dev/null << EOF
[Unit]
Description=Voting Backend Service
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$(pwd)
Environment=PATH=$(pwd)/venv/bin
ExecStart=$(pwd)/venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF

        # Перезагрузка systemd
        sudo systemctl daemon-reload
        
        print_message "Systemd сервисы созданы"
    else
        print_message "Systemd сервисы создаются только для Linux"
    fi
}

# Основная функция
main() {
    print_header "Настройка системы приватного голосования"
    
    check_os
    check_dependencies
    create_directories
    create_config_files
    create_ssl_certificates
    setup_python_env
    setup_node_env
    setup_database
    run_tests
    
    if [[ "$OS" == "linux" ]]; then
        create_systemd_services
    fi
    
    print_header "Настройка завершена!"
    print_message "Для запуска системы выполните:"
    print_message "  docker-compose up -d"
    print_message "  или"
    print_message "  ./scripts/start.sh"
    print_message ""
    print_message "Доступные сервисы:"
    print_message "  Frontend: http://localhost:3000"
    print_message "  Backend API: http://localhost:8000"
    print_message "  API Docs: http://localhost:8000/docs"
    print_message "  Grafana: http://localhost:3001"
    print_message "  Kibana: http://localhost:5601"
    print_message "  Prometheus: http://localhost:9090"
}

# Обработка аргументов командной строки
case "${1:-}" in
    --help|-h)
        echo "Использование: $0 [опции]"
        echo ""
        echo "Опции:"
        echo "  --help, -h     Показать эту справку"
        echo "  --test-only    Запустить только тесты"
        echo "  --no-docker    Пропустить настройку Docker"
        echo ""
        exit 0
        ;;
    --test-only)
        run_tests
        exit 0
        ;;
    --no-docker)
        print_warning "Пропуск настройки Docker"
        SKIP_DOCKER=true
        ;;
esac

# Запуск основной функции
main
