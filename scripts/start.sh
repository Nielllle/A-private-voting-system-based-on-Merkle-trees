#!/bin/bash

# Скрипт для запуска системы приватного голосования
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

# Проверка Docker
check_docker() {
    print_header "Проверка Docker"
    
    if ! command -v docker &> /dev/null; then
        print_error "Docker не найден. Пожалуйста, установите Docker."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose не найден. Пожалуйста, установите Docker Compose."
        exit 1
    fi
    
    if ! docker info &> /dev/null; then
        print_error "Docker не запущен. Пожалуйста, запустите Docker."
        exit 1
    fi
    
    print_message "Docker готов к работе"
}

# Остановка существующих контейнеров
stop_containers() {
    print_header "Остановка существующих контейнеров"
    
    if [ "$(docker-compose ps -q)" ]; then
        print_message "Остановка запущенных контейнеров..."
        docker-compose down
    else
        print_message "Контейнеры не запущены"
    fi
}

# Сборка образов
build_images() {
    print_header "Сборка Docker образов"
    
    print_message "Сборка образов..."
    docker-compose build --no-cache
    
    print_message "Образы собраны успешно"
}

# Запуск контейнеров
start_containers() {
    print_header "Запуск контейнеров"
    
    print_message "Запуск инфраструктурных сервисов..."
    docker-compose up -d postgres redis ganache
    
    print_message "Ожидание запуска баз данных..."
    sleep 15
    
    print_message "Запуск основных сервисов..."
    docker-compose up -d backend frontend
    
    print_message "Ожидание запуска основных сервисов..."
    sleep 10
    
    print_message "Запуск мониторинга..."
    docker-compose up -d prometheus grafana elasticsearch kibana logstash
    
    print_message "Запуск фоновых задач..."
    docker-compose up -d celery_worker celery_beat flower
    
    print_message "Запуск веб-сервера..."
    docker-compose up -d nginx
    
    print_message "Все сервисы запущены"
}

# Проверка состояния сервисов
check_services() {
    print_header "Проверка состояния сервисов"
    
    services=(
        "postgres:5432"
        "redis:6379"
        "backend:8000"
        "frontend:3000"
        "ganache:8545"
        "nginx:80"
        "prometheus:9090"
        "grafana:3001"
        "elasticsearch:9200"
        "kibana:5601"
    )
    
    for service in "${services[@]}"; do
        name=$(echo $service | cut -d':' -f1)
        port=$(echo $service | cut -d':' -f2)
        
        if docker-compose ps | grep -q "$name.*Up"; then
            print_message "✓ $name запущен на порту $port"
        else
            print_warning "✗ $name не запущен"
        fi
    done
}

# Применение миграций базы данных
run_migrations() {
    print_header "Применение миграций базы данных"
    
    print_message "Применение миграций..."
    docker-compose exec backend alembic upgrade head
    
    print_message "Миграции применены успешно"
}

# Создание администратора
create_admin() {
    print_header "Создание администратора"
    
    print_message "Создание пользователя администратора..."
    docker-compose exec backend python -c "
from core.database import AsyncSessionLocal
from models.voting import User
import asyncio

async def create_admin():
    async with AsyncSessionLocal() as session:
        admin = User(
            username='admin',
            email='admin@voting-system.com',
            hashed_password='\$2b\$12\$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4/8J.5.2.2',  # admin123
            is_admin=True,
            is_active=True
        )
        session.add(admin)
        await session.commit()
        print('Администратор создан: admin / admin123')

asyncio.run(create_admin())
"
    
    print_message "Администратор создан: admin / admin123"
}

# Показать информацию о доступе
show_access_info() {
    print_header "Информация о доступе"
    
    echo -e "${GREEN}Система голосования запущена!${NC}"
    echo ""
    echo -e "${BLUE}Основные сервисы:${NC}"
    echo -e "  Frontend:      ${YELLOW}http://localhost:3000${NC}"
    echo -e "  Backend API:   ${YELLOW}http://localhost:8000${NC}"
    echo -e "  API Docs:      ${YELLOW}http://localhost:8000/docs${NC}"
    echo ""
    echo -e "${BLUE}Мониторинг:${NC}"
    echo -e "  Grafana:       ${YELLOW}http://localhost:3001${NC} (admin/admin)"
    echo -e "  Prometheus:    ${YELLOW}http://localhost:9090${NC}"
    echo -e "  Kibana:        ${YELLOW}http://localhost:5601${NC}"
    echo -e "  Flower:        ${YELLOW}http://localhost:5555${NC}"
    echo ""
    echo -e "${BLUE}Блокчейн:${NC}"
    echo -e "  Ganache:       ${YELLOW}http://localhost:8545${NC}"
    echo ""
    echo -e "${BLUE}Администратор:${NC}"
    echo -e "  Логин:         ${YELLOW}admin${NC}"
    echo -e "  Пароль:        ${YELLOW}admin123${NC}"
    echo ""
    echo -e "${BLUE}Полезные команды:${NC}"
    echo -e "  Логи:          ${YELLOW}docker-compose logs -f [service]${NC}"
    echo -e "  Остановка:     ${YELLOW}docker-compose down${NC}"
    echo -e "  Перезапуск:    ${YELLOW}docker-compose restart [service]${NC}"
    echo -e "  Статус:        ${YELLOW}docker-compose ps${NC}"
}

# Показать логи
show_logs() {
    local service=${1:-""}
    
    if [ -n "$service" ]; then
        print_message "Показ логов для сервиса: $service"
        docker-compose logs -f "$service"
    else
        print_message "Показ логов всех сервисов"
        docker-compose logs -f
    fi
}

# Основная функция
main() {
    case "${1:-start}" in
        start)
            check_docker
            stop_containers
            build_images
            start_containers
            run_migrations
            create_admin
            check_services
            show_access_info
            ;;
        stop)
            print_header "Остановка системы"
            docker-compose down
            print_message "Система остановлена"
            ;;
        restart)
            print_header "Перезапуск системы"
            docker-compose restart
            print_message "Система перезапущена"
            ;;
        status)
            print_header "Статус сервисов"
            docker-compose ps
            check_services
            ;;
        logs)
            show_logs "$2"
            ;;
        migrate)
            run_migrations
            ;;
        admin)
            create_admin
            ;;
        build)
            build_images
            ;;
        clean)
            print_header "Очистка системы"
            docker-compose down -v
            docker system prune -f
            print_message "Система очищена"
            ;;
        --help|-h)
            echo "Использование: $0 [команда]"
            echo ""
            echo "Команды:"
            echo "  start      Запустить систему (по умолчанию)"
            echo "  stop       Остановить систему"
            echo "  restart    Перезапустить систему"
            echo "  status     Показать статус сервисов"
            echo "  logs       Показать логи (опционально: имя сервиса)"
            echo "  migrate    Применить миграции базы данных"
            echo "  admin      Создать пользователя администратора"
            echo "  build      Собрать Docker образы"
            echo "  clean      Остановить и очистить все данные"
            echo "  --help     Показать эту справку"
            echo ""
            exit 0
            ;;
        *)
            print_error "Неизвестная команда: $1"
            echo "Используйте '$0 --help' для справки"
            exit 1
            ;;
    esac
}

# Запуск основной функции
main "$@"
