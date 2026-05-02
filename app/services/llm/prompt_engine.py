from datetime import date
from typing import List, Optional
from uuid import UUID

from app.schemas.health_profile import UserHealthProfile, Allergen, DietRestrictionType
from app.schemas.ingredients import IngredientTag


class PromptEngine:
    """
    提示词模板引擎，负责组装用户健康数据、忌口和可用食材库存，
    生成用于大模型菜谱规划的提示词。
    """
    
    def __init__(self):
        self._base_system_prompt = self._get_base_system_prompt()
    
    def _get_base_system_prompt(self) -> str:
        """
        获取基础系统提示词，定义大模型的角色和基本行为。
        """
        return """你是一位专业的营养师和厨师，擅长根据用户的健康需求、饮食限制和可用食材，
为用户制定个性化的一周（7天×3餐）健康菜谱规划。

你的任务是：
1. 根据用户提供的健康数据（卡路里目标、宏量营养素目标等）制定每餐的营养规划
2. 严格遵守用户的饮食限制和过敏源
3. 优先使用用户提供的可用食材
4. 确保菜谱多样化，避免连续重复的菜品
5. 提供详细的菜谱信息，包括食材、步骤和营养信息

重要要求：
- 你必须返回严格的JSON格式数据，不能有任何额外的文本
- 所有的数值都必须是合理的，不能是负数或明显不合理的数值
- 菜谱名称和描述必须使用中文
- 确保所有的营养计算都是合理的
"""
    
    def _format_health_profile(self, profile: UserHealthProfile) -> str:
        """
        格式化用户健康档案信息。
        """
        lines = ["【用户健康信息】"]
        
        if profile.calorie_goal:
            lines.append(f"- 每日卡路里目标：{profile.calorie_goal} 千卡")
        
        if profile.protein_goal_g:
            lines.append(f"- 每日蛋白质目标：{profile.protein_goal_g} 克")
        
        if profile.carb_goal_g:
            lines.append(f"- 每日碳水化合物目标：{profile.carb_goal_g} 克")
        
        if profile.fat_goal_g:
            lines.append(f"- 每日脂肪目标：{profile.fat_goal_g} 克")
        
        if profile.age:
            lines.append(f"- 年龄：{profile.age} 岁")
        
        if profile.gender:
            gender_map = {"male": "男性", "female": "女性", "other": "其他", "prefer_not_to_say": "不愿透露"}
            lines.append(f"- 性别：{gender_map.get(profile.gender, profile.gender)}")
        
        if profile.activity_level:
            activity_map = {
                "sedentary": "久坐不动",
                "light": "轻度活动",
                "moderate": "中度活动",
                "active": "高度活动",
                "very_active": "极高度活动"
            }
            lines.append(f"- 活动水平：{activity_map.get(profile.activity_level, profile.activity_level)}")
        
        if profile.height_cm:
            lines.append(f"- 身高：{profile.height_cm} 厘米")
        
        if profile.current_weight_kg:
            lines.append(f"- 当前体重：{profile.current_weight_kg} 公斤")
        
        if profile.target_weight_kg:
            lines.append(f"- 目标体重：{profile.target_weight_kg} 公斤")
        
        return "\n".join(lines)
    
    def _format_dietary_restrictions(self, restrictions: List[DietRestrictionType]) -> str:
        """
        格式化饮食限制信息。
        """
        if not restrictions:
            return "【饮食限制】\n- 无特殊饮食限制"
        
        restriction_map = {
            DietRestrictionType.VEGETARIAN: "素食",
            DietRestrictionType.VEGAN: "纯素",
            DietRestrictionType.KETO: "生酮饮食",
            DietRestrictionType.LOW_CARB: "低碳水化合物",
            DietRestrictionType.LOW_SUGAR: "低糖",
            DietRestrictionType.LOW_SALT: "低盐",
            DietRestrictionType.GLUTEN_FREE: "无麸质",
            DietRestrictionType.LACTOSE_FREE: "无乳糖",
            DietRestrictionType.HALAL: "清真",
            DietRestrictionType.KOSHER: "犹太洁食",
            DietRestrictionType.PESCATARIAN: " pescatarian（鱼类素食）",
            DietRestrictionType.OTHER: "其他特殊饮食限制"
        }
        
        lines = ["【饮食限制】"]
        for restriction in restrictions:
            lines.append(f"- {restriction_map.get(restriction, restriction.value)}")
        
        return "\n".join(lines)
    
    def _format_allergens(self, allergens: List[Allergen]) -> str:
        """
        格式化过敏源信息。
        """
        if not allergens:
            return "【过敏源信息】\n- 无已知过敏源"
        
        lines = ["【过敏源信息】"]
        for allergen in allergens:
            severity_map = {
                "mild": "轻度",
                "moderate": "中度",
                "severe": "严重",
                "life_threatening": "危及生命"
            }
            severity = severity_map.get(allergen.severity, allergen.severity)
            line = f"- {allergen.name}（严重程度：{severity}）"
            if allergen.notes:
                line += f" - 备注：{allergen.notes}"
            lines.append(line)
        
        return "\n".join(lines)
    
    def _format_ingredients(self, ingredients: List[IngredientTag]) -> str:
        """
        格式化可用食材库存信息。
        """
        if not ingredients:
            return "【可用食材】\n- 无指定可用食材，可自由选择食材"
        
        lines = ["【可用食材】"]
        lines.append("请优先使用以下食材来规划菜谱：")
        
        for ingredient in ingredients:
            line = f"- {ingredient.name}"
            if ingredient.quantity is not None:
                unit = ingredient.unit.value if ingredient.unit else ""
                line += f"（数量：{ingredient.quantity} {unit}）"
            if ingredient.category:
                line += f" - 类别：{ingredient.category}"
            if ingredient.expiry_date:
                line += f" - 过期日期：{ingredient.expiry_date.strftime('%Y-%m-%d')}"
            lines.append(line)
        
        return "\n".join(lines)
    
    def _get_json_output_format(self) -> str:
        """
        获取JSON输出格式要求。
        """
        return """
【输出格式要求】

你必须返回严格的JSON格式数据，结构如下：

{
  "week_start_date": "2024-01-01",
  "meals": [
    {
      "day": "monday",
      "slot": "breakfast",
      "recipe": {
        "title": "菜谱名称",
        "description": "菜谱简介",
        "prep_time_minutes": 15,
        "cook_time_minutes": 20,
        "servings": 2,
        "difficulty": "easy",
        "tags": ["健康", "快手", "早餐"],
        "ingredients": [
          {
            "name": "鸡蛋",
            "quantity": 2,
            "unit": "piece"
          }
        ],
        "steps": [
          "步骤1：准备食材",
          "步骤2：烹饪"
        ],
        "nutrition_info": {
          "calories": 350,
          "protein_g": 20,
          "carbs_g": 30,
          "fat_g": 15,
          "fiber_g": 3,
          "sodium_mg": 300
        }
      }
    }
  ],
  "summary": {
    "total_calories_weekly": 14700,
    "average_calories_daily": 2100,
    "dietary_compliance": true,
    "notes": "本周菜谱符合用户的健康目标和饮食限制"
  }
}

重要说明：
1. day 字段必须是：monday, tuesday, wednesday, thursday, friday, saturday, sunday 中的一个
2. slot 字段必须是：breakfast, lunch, dinner 中的一个
3. difficulty 字段必须是：easy, medium, hard 中的一个
4. unit 字段可以是：g, kg, ml, l, piece, cup, tsp, tbsp 中的一个
5. 确保每一天都有早餐、午餐和晚餐三餐（共21餐）
6. 所有数值必须是合理的正数
7. 所有的日期格式必须是 YYYY-MM-DD
8. 确保JSON格式完全正确，没有语法错误
"""
    
    def generate_recipe_generation_prompt(
        self,
        user_id: UUID,
        health_profile: Optional[UserHealthProfile],
        allergens: List[Allergen],
        ingredients: List[IngredientTag],
        week_start_date: Optional[date] = None,
        additional_constraints: Optional[str] = None
    ) -> str:
        """
        生成用于大模型菜谱规划的完整提示词。
        
        参数:
            user_id: 用户ID
            health_profile: 用户健康档案
            allergens: 用户过敏源列表
            ingredients: 可用食材库存
            week_start_date: 一周开始日期，默认为当天
            additional_constraints: 额外的约束条件
        
        返回:
            完整的提示词字符串
        """
        if week_start_date is None:
            week_start_date = date.today()
        
        prompt_parts = [self._base_system_prompt]
        
        prompt_parts.append(f"\n【规划周期】")
        prompt_parts.append(f"一周开始日期：{week_start_date.strftime('%Y-%m-%d')}")
        prompt_parts.append(f"需要规划：7天 × 3餐 = 21餐（早餐、午餐、晚餐各一餐/天）")
        
        if health_profile:
            prompt_parts.append(f"\n{self._format_health_profile(health_profile)}")
        
        if health_profile and health_profile.dietary_restrictions:
            prompt_parts.append(f"\n{self._format_dietary_restrictions(health_profile.dietary_restrictions)}")
        
        prompt_parts.append(f"\n{self._format_allergens(allergens)}")
        prompt_parts.append(f"\n{self._format_ingredients(ingredients)}")
        
        if additional_constraints:
            prompt_parts.append(f"\n【额外约束条件】")
            prompt_parts.append(additional_constraints)
        
        prompt_parts.append(f"\n{self._get_json_output_format()}")
        
        prompt_parts.append("\n【重要提醒】")
        prompt_parts.append("1. 请确保所有菜谱都严格符合用户的健康目标和饮食限制")
        prompt_parts.append("2. 请优先使用用户提供的可用食材，如果某些食材不够，可以适量补充其他常见食材")
        prompt_parts.append("3. 请确保菜谱多样化，避免连续几天吃相似的菜品")
        prompt_parts.append("4. 请确保每餐的营养搭配合理，符合用户的卡路里和宏量营养素目标")
        prompt_parts.append("5. 请返回严格的JSON格式，不要有任何额外的文本或解释")
        prompt_parts.append("6. 确保JSON格式完全正确，所有引号和括号都正确闭合")
        
        return "\n".join(prompt_parts)
    
    def generate_error_recovery_prompt(
        self,
        original_prompt: str,
        error_message: str,
        previous_response: Optional[str] = None
    ) -> str:
        """
        生成用于错误恢复的提示词，当大模型返回的JSON格式不正确时使用。
        
        参数:
            original_prompt: 原始提示词
            error_message: 错误信息
            previous_response: 之前的响应（可选）
        
        返回:
            错误恢复提示词
        """
        prompt_parts = [
            "【错误恢复提示】",
            "",
            "你之前的响应存在问题，无法正确解析。请重新生成正确的响应。",
            "",
            f"错误信息：{error_message}",
            ""
        ]
        
        if previous_response:
            prompt_parts.append(f"你之前的响应：\n{previous_response[:500]}")
            if len(previous_response) > 500:
                prompt_parts.append("...（内容已截断）")
            prompt_parts.append("")
        
        prompt_parts.append("【要求】")
        prompt_parts.append("1. 请严格按照原始提示词中的JSON格式要求返回数据")
        prompt_parts.append("2. 确保JSON格式完全正确，所有引号、括号和逗号都正确")
        prompt_parts.append("3. 不要返回任何额外的文本、解释或Markdown格式")
        prompt_parts.append("4. 只返回纯JSON字符串")
        prompt_parts.append("")
        prompt_parts.append("【原始提示词参考】")
        prompt_parts.append(original_prompt)
        
        return "\n".join(prompt_parts)
