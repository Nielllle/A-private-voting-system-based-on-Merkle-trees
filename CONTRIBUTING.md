# Руководство по внесению вклада

Спасибо за ваш интерес к проекту системы приватного голосования! Мы приветствуем вклад от сообщества.

## Как внести вклад

### 1. Сообщение об ошибках

Если вы обнаружили ошибку, пожалуйста:

1. Проверьте, что ошибка еще не была зарегистрирована в [Issues](../../issues)
2. Создайте новый issue с подробным описанием:
   - Описание проблемы
   - Шаги для воспроизведения
   - Ожидаемое поведение
   - Фактическое поведение
   - Версия системы и окружение

### 2. Предложение улучшений

Для предложения новых функций:

1. Создайте issue с префиксом "Feature Request"
2. Опишите предлагаемую функцию
3. Объясните, зачем она нужна
4. Предложите возможную реализацию

### 3. Внесение кода

#### Настройка окружения

1. Форкните репозиторий
2. Клонируйте ваш форк:
   ```bash
   git clone https://github.com/your-username/private-voting-system.git
   cd private-voting-system
   ```

3. Создайте виртуальное окружение:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # или
   venv\Scripts\activate     # Windows
   ```

4. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   cd frontend
   npm install
   cd ..
   ```

5. Настройте базу данных:
   ```bash
   ./scripts/setup/setup.sh
   ```

#### Процесс разработки

1. Создайте ветку для вашей функции:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Внесите изменения в код

3. Запустите тесты:
   ```bash
   # Backend тесты
   cd backend
   pytest tests/ -v
   
   # Frontend тесты
   cd ../frontend
   npm test
   ```

4. Проверьте код:
   ```bash
   # Backend
   cd backend
   black .
   flake8 .
   mypy .
   
   # Frontend
   cd ../frontend
   npm run lint
   npm run type-check
   ```

5. Зафиксируйте изменения:
   ```bash
   git add .
   git commit -m "feat: описание вашего изменения"
   ```

6. Отправьте изменения:
   ```bash
   git push origin feature/your-feature-name
   ```

7. Создайте Pull Request

## Стандарты кода

### Python (Backend)

- Следуйте PEP 8
- Используйте type hints
- Пишите docstrings для всех функций и классов
- Покрывайте код тестами (минимум 80%)

Пример:
```python
def calculate_merkle_root(leaves: List[str]) -> str:
    """
    Вычисляет корень Merkle-дерева из списка листьев.
    
    Args:
        leaves: Список хешей листьев
        
    Returns:
        Хеш корня дерева
        
    Raises:
        ValueError: Если список листьев пуст
    """
    if not leaves:
        raise ValueError("Список листьев не может быть пустым")
    
    # Реализация...
    return root_hash
```

### TypeScript/React (Frontend)

- Используйте TypeScript строго
- Следуйте ESLint правилам
- Используйте функциональные компоненты с хуками
- Применяйте принципы доступности (a11y)

Пример:
```typescript
interface VotingCardProps {
  session: VotingSession;
  onVote: (choice: 'yes' | 'no') => void;
  canVote: boolean;
}

const VotingCard: React.FC<VotingCardProps> = ({
  session,
  onVote,
  canVote
}) => {
  // Реализация компонента
};
```

### Solidity (Smart Contracts)

- Следуйте Solidity Style Guide
- Используйте OpenZeppelin контракты
- Пишите NatSpec комментарии
- Покрывайте тестами

Пример:
```solidity
/**
 * @title VotingContract
 * @dev Контракт для приватного голосования
 */
contract VotingContract {
    /**
     * @dev Подача голоса
     * @param sessionId ID сессии голосования
     * @param commitment Обязательство по голосу
     */
    function castVote(uint256 sessionId, bytes32 commitment) external {
        // Реализация...
    }
}
```

## Структура коммитов

Используйте Conventional Commits:

- `feat:` новая функция
- `fix:` исправление ошибки
- `docs:` изменения в документации
- `style:` форматирование, отсутствующие точки с запятой и т.д.
- `refactor:` рефакторинг кода
- `test:` добавление тестов
- `chore:` обновление задач сборки, настроек и т.д.

Примеры:
```
feat: добавить поддержку множественных сессий голосования
fix: исправить утечку памяти в Merkle-дереве
docs: обновить README с инструкциями по установке
test: добавить интеграционные тесты для API
```

## Тестирование

### Backend тесты

```bash
# Все тесты
pytest tests/ -v

# Только unit тесты
pytest tests/unit/ -v

# Только интеграционные тесты
pytest tests/integration/ -v

# С покрытием кода
pytest tests/ --cov=backend --cov-report=html
```

### Frontend тесты

```bash
# Запуск тестов
npm test

# Тесты с покрытием
npm run test:coverage

# E2E тесты
npm run test:e2e
```

### Smart Contract тесты

```bash
# Hardhat тесты
npx hardhat test

# Brownie тесты
brownie test
```

## Документация

- Обновляйте README.md при добавлении новых функций
- Добавляйте комментарии к коду
- Создавайте документацию API
- Обновляйте архитектурную документацию

## Безопасность

- Не коммитьте секреты (API ключи, пароли, приватные ключи)
- Используйте переменные окружения для конфигурации
- Следуйте принципам безопасности в коде
- Сообщайте о уязвимостях безопасности приватно

## Вопросы и поддержка

- GitHub Issues для багов и предложений
- GitHub Discussions для общих вопросов
- Email: security@voting-system.com для вопросов безопасности

## Лицензия

Внося вклад в проект, вы соглашаетесь, что ваш вклад будет лицензирован под MIT License.

## Признание

Все участники будут упомянуты в файле CONTRIBUTORS.md.

---

Спасибо за ваш вклад в развитие системы приватного голосования! 🗳️
