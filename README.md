# SmartPantry-AI

A modular web planner that utilizes LLMs to generate tailored weekly meal plans and automatically curates structured grocery lists based on dietary constraints.

## 功能特性

### 核心功能
- **健康档案管理**：管理用户的健康数据，包括身高、体重、年龄、性别、活动水平、卡路里目标、宏量营养素目标和饮食限制
- **过敏源管理**：记录用户的过敏源信息及严重程度
- **食材库存管理**：同步和管理用户的可用食材库存
- **智能菜谱生成**：基于大模型，根据用户健康数据、饮食限制和可用食材自动生成一周（7天×3餐）的详细菜谱计划
- **日历管理**：管理每周的餐食计划，支持添加、移动、替换和删除菜谱

### 智能菜谱生成器特性
- **提示词工程**：专业的提示词模板引擎，智能组装用户健康数据、忌口和可用食材
- **结构化输出**：强制大模型返回严格的JSON格式数据
- **重试机制**：完善的解析异常重试兜底机制
- **营养平衡**：根据用户的卡路里和宏量营养素目标优化菜谱
- **饮食限制遵守**：严格遵守用户的饮食限制和过敏源要求
- **食材优先使用**：优先使用用户提供的可用食材

## 项目结构

```
SmartPantry-AI/
├── app/
│   ├── __init__.py
│   ├── main.py                          # FastAPI应用入口
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── calendar.py                  # 日历管理API
│   │   ├── health_profile.py            # 健康档案管理API
│   │   ├── ingredients.py               # 食材库存管理API
│   │   └── recipe_generator.py          # 菜谱生成API
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── calendar.py                  # 日历数据模型
│   │   ├── health_profile.py            # 健康档案数据模型
│   │   ├── ingredients.py               # 食材数据模型
│   │   └── recipe_generator.py          # 菜谱生成数据模型
│   └── services/
│       ├── __init__.py
│       └── llm/
│           ├── __init__.py
│           ├── prompt_engine.py         # 提示词模板引擎
│           ├── llm_service.py           # 大模型服务
│           └── recipe_generator.py      # 菜谱生成服务
├── tests/
│   ├── __init__.py
│   ├── test_calendar_schema.py
│   ├── test_health_profile_schema.py
│   ├── test_ingredients_schema.py
│   ├── test_prompt_engine.py            # 提示词引擎测试
│   ├── test_recipe_generator_schema.py  # 菜谱生成模型测试
│   └── test_llm_service.py              # LLM服务测试
├── pyproject.toml
├── README.md
└── run_server.py
```

## 安装与配置

### 环境要求
- Python 3.10+
- pip 或 poetry

### 安装依赖

```bash
# 使用pip
pip install -e .

# 使用poetry
poetry install
```

### 开发依赖

```bash
# 使用pip
pip install -e ".[dev]"

# 使用poetry
poetry install --with dev
```

### 环境变量配置

大模型服务需要配置以下环境变量：

```bash
# 必填：大模型API密钥
export LLM_API_KEY="your-api-key-here"

# 可选：模型选择（默认：gpt-3.5-turbo）
export LLM_MODEL="gpt-4"

# 可选：API基础URL（用于兼容OpenAI API的其他服务）
export LLM_BASE_URL="https://api.openai.com/v1"

# 可选：温度参数（默认：0.7）
export LLM_TEMPERATURE="0.7"

# 可选：最大token数（默认：4096）
export LLM_MAX_TOKENS="4096"

# 可选：超时时间（秒，默认：60）
export LLM_TIMEOUT="60"

# 可选：最大重试次数（默认：3）
export LLM_MAX_RETRIES="3"

# 可选：重试延迟（秒，默认：1.0）
export LLM_RETRY_DELAY="1.0"
```

## 快速开始

### 启动服务

```bash
# 方式1：使用uvicorn直接运行
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 方式2：使用run_server.py
python run_server.py
```

服务启动后，访问：
- API文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

### 基本使用流程

1. **创建用户健康档案**
2. **添加过敏源信息**（可选）
3. **同步食材库存**（可选）
4. **生成一周菜谱计划**
5. **查看和管理日历**

## API 使用示例

### 1. 健康档案管理

#### 创建健康档案
```bash
curl -X POST "http://localhost:8000/api/v1/health-profile" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "height_cm": 175,
    "current_weight_kg": 70,
    "target_weight_kg": 65,
    "calorie_goal": 2000,
    "protein_goal_g": 150,
    "carb_goal_g": 200,
    "fat_goal_g": 65,
    "age": 30,
    "gender": "male",
    "activity_level": "moderate",
    "dietary_restrictions": ["vegetarian", "low_sugar"]
  }'
```

#### 添加过敏源
```bash
curl -X POST "http://localhost:8000/api/v1/health-profile/3fa85f64-5717-4562-b3fc-2c963f66afa6/allergens" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Peanuts",
    "category": "food",
    "severity": "severe",
    "notes": "Cross-contamination risk"
  }'
```

### 2. 食材库存管理

#### 同步食材
```bash
curl -X POST "http://localhost:8000/api/v1/ingredients/sync" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "sync_items": [
      {
        "action": "add",
        "ingredient": {
          "id": "3fa85f64-5717-4562-b3fc-2c963f66afa7",
          "name": "Chicken Breast",
          "quantity": 500,
          "unit": "g",
          "category": "Meat"
        }
      },
      {
        "action": "add",
        "ingredient": {
          "id": "3fa85f64-5717-4562-b3fc-2c963f66afa8",
          "name": "Broccoli",
          "quantity": 300,
          "unit": "g",
          "category": "Vegetable"
        }
      }
    ]
  }'
```

### 3. 菜谱生成

#### 生成一周菜谱
```bash
curl -X POST "http://localhost:8000/api/v1/recipe-generator/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "week_start_date": "2024-05-01",
    "additional_constraints": "请优先考虑快手菜，每道菜准备时间不超过30分钟"
  }'
```

#### 检查生成器状态
```bash
curl "http://localhost:8000/api/v1/recipe-generator/status"
```

#### 预览提示词（调试用）
```bash
curl -X POST "http://localhost:8000/api/v1/recipe-generator/preview-prompt" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "week_start_date": "2024-05-01"
  }'
```

### 4. 日历管理

#### 获取周日历
```bash
curl "http://localhost:8000/api/v1/calendar/3fa85f64-5717-4562-b3fc-2c963f66afa6/2024-05-01"
```

#### 更新日历
```bash
curl -X POST "http://localhost:8000/api/v1/calendar/update" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "update_type": "add",
    "week_start_date": "2024-05-01",
    "target_cell": {
      "day": "monday",
      "slot": "breakfast"
    },
    "recipe": {
      "id": "3fa85f64-5717-4562-b3fc-2c963f66afa9",
      "title": "Tomato Egg Stir Fry",
      "prep_time_minutes": 10,
      "cook_time_minutes": 15,
      "servings": 2,
      "difficulty": "easy"
    }
  }'
```

## 核心模块说明

### 提示词模板引擎 (`app/services/llm/prompt_engine.py`)

**功能**：负责组装用户健康数据、忌口和可用食材库存，生成专业的提示词。

**主要组件**：
- `_format_health_profile()`: 格式化用户健康数据
- `_format_dietary_restrictions()`: 格式化饮食限制
- `_format_allergens()`: 格式化过敏源信息
- `_format_ingredients()`: 格式化可用食材
- `_get_json_output_format()`: 定义JSON输出格式要求
- `generate_recipe_generation_prompt()`: 生成完整的菜谱生成提示词
- `generate_error_recovery_prompt()`: 生成错误恢复提示词

### 大模型服务 (`app/services/llm/llm_service.py`)

**功能**：提供大模型调用接口，包括JSON输出强制和重试机制。

**主要组件**：
- `LLMConfig`: 大模型配置类
- `BaseLLMService`: 大模型服务抽象基类
- `OpenAICompatibleService`: OpenAI兼容API实现
- `JSONOutputService`: JSON输出服务，带解析和验证
- `create_llm_service_from_env()`: 从环境变量创建服务实例

**重试机制**：
- API调用重试：最多3次（可配置）
- JSON解析重试：最多2次（可配置）
- 指数退避延迟

### 菜谱生成器 (`app/services/llm/recipe_generator.py`)

**功能**：整合提示词引擎和LLM服务，生成一周的详细菜谱计划。

**主要方法**：
- `generate_weekly_plan()`: 生成一周菜谱计划
- `regenerate_meal()`: 重新生成指定餐食

**输入数据**：
- 用户健康档案（卡路里目标、宏量营养素目标、饮食限制等）
- 用户过敏源列表
- 可用食材库存
- 一周开始日期
- 额外约束条件

**输出数据**：
- 结构化的 `GeneratedWeeklyPlan` 对象，包含：
  - 21餐的详细菜谱（7天×3餐）
  - 每周营养摘要
  - 饮食合规性检查
  - 食材利用率

## 数据模型说明

### 菜谱生成相关模型 (`app/schemas/recipe_generator.py`)

#### `GeneratedWeeklyPlan`
一周菜谱计划，包含：
- `week_start_date`: 一周开始日期
- `meals`: 21个 `MealEntry` 对象
- `summary`: `WeeklyPlanSummary` 对象
- `metadata`: 额外元数据

#### `MealEntry`
单餐条目，包含：
- `day`: 星期几（monday-sunday）
- `slot`: 时段（breakfast/lunch/dinner）
- `recipe`: `GeneratedRecipe` 对象

#### `GeneratedRecipe`
详细菜谱，包含：
- `title`: 菜谱名称
- `description`: 描述
- `prep_time_minutes`: 准备时间
- `cook_time_minutes`: 烹饪时间
- `servings`: 份量
- `difficulty`: 难度（easy/medium/hard）
- `tags`: 标签列表
- `ingredients`: `RecipeIngredient` 列表
- `steps`: 烹饪步骤列表
- `nutrition_info`: `NutritionInfo` 对象
- `tips`: 小贴士列表

#### `NutritionInfo`
营养信息，包含：
- `calories`: 卡路里
- `protein_g`: 蛋白质（克）
- `carbs_g`: 碳水化合物（克）
- `fat_g`: 脂肪（克）
- `fiber_g`: 膳食纤维（克）
- `sodium_mg`: 钠（毫克）
- `sugar_g`: 糖（克）

#### `WeeklyPlanSummary`
每周计划摘要，包含：
- `total_calories_weekly`: 一周总卡路里
- `average_calories_daily`: 每日平均卡路里
- `dietary_compliance`: 是否符合饮食限制
- `ingredient_utilization`: 食材利用率（0-1）
- `variety_score`: 多样性评分（0-1）
- `notes`: 备注
- `warnings`: 警告列表

## 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_prompt_engine.py
pytest tests/test_llm_service.py
pytest tests/test_recipe_generator_schema.py

# 运行测试并生成覆盖率报告
pytest --cov=app

# 运行测试并显示详细输出
pytest -v
```

## 开发指南

### 添加新的饮食限制类型

在 `app/schemas/health_profile.py` 中的 `DietRestrictionType` 枚举添加新类型：

```python
class DietRestrictionType(str, Enum):
    # ... 现有类型
    NEW_TYPE = "new_type"
```

然后在 `app/services/llm/prompt_engine.py` 中的 `_format_dietary_restrictions` 方法添加对应的中文描述：

```python
restriction_map = {
    # ... 现有映射
    DietRestrictionType.NEW_TYPE: "新限制类型中文描述",
}
```

### 切换大模型提供商

由于使用了 `OpenAICompatibleService`，任何兼容OpenAI API的服务都可以使用。只需设置环境变量：

```bash
# 例如使用Azure OpenAI
export LLM_BASE_URL="https://your-resource.openai.azure.com/openai/deployments/your-deployment"
export LLM_API_KEY="your-azure-api-key"
```

### 扩展提示词

在 `app/services/llm/prompt_engine.py` 中修改 `_base_system_prompt` 或添加新的格式化方法来扩展提示词功能。

## 注意事项

1. **API密钥安全**：不要将API密钥提交到版本控制，使用环境变量或配置文件
2. **成本控制**：大模型API调用会产生费用，建议在开发环境使用较低成本的模型
3. **数据验证**：虽然大模型返回的数据会经过验证，但建议在生产环境中增加额外的数据校验
4. **并发处理**：大模型调用可能需要较长时间，建议在生产环境中使用异步处理和任务队列

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！
