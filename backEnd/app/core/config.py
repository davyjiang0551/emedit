from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ai_provider: str = "deepseek"

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    # 现病史生成调用参数
    ai_complete_temperature: float = 0.7
    ai_complete_max_tokens: int = 1000

    # 全病历/单节点扩充参数
    ai_enhance_temperature: float = 0.7
    ai_enhance_max_tokens: int = 4000

    # 质控检查调用参数
    ai_qc_temperature: float = 0.3
    ai_qc_max_tokens: int = 2000

    class Config:
        env_file = ".env"


settings = Settings()
