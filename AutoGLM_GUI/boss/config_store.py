"""Boss 配置存储模块"""

from pathlib import Path

from AutoGLM_GUI.logger import logger
from AutoGLM_GUI.schemas import ApplyConfig

# 默认配置目录
DEFAULT_CONFIG_DIR = Path.home() / ".config" / "autoglm"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "boss_config.json"


class BossConfigStore:
    """Boss 配置存储管理器"""

    def __init__(self, config_path: Path | None = None):
        self.config_path = config_path or DEFAULT_CONFIG_FILE

    def save_config(self, config: ApplyConfig) -> None:
        """保存配置到文件"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(config.model_dump_json(indent=2), encoding="utf-8")
        logger.info(f"Boss 配置已保存到 {self.config_path}")

    def load_config(self) -> ApplyConfig | None:
        """从文件加载配置，不存在则返回 None"""
        if not self.config_path.exists():
            logger.debug(f"配置文件不存在: {self.config_path}")
            return None

        try:
            content = self.config_path.read_text(encoding="utf-8")
            config = ApplyConfig.model_validate_json(content)
            logger.debug(f"已加载 Boss 配置: {self.config_path}")
            return config
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            return None

    def delete_config(self) -> bool:
        """删除配置文件"""
        if self.config_path.exists():
            self.config_path.unlink()
            logger.info(f"已删除配置文件: {self.config_path}")
            return True
        return False

    def exists(self) -> bool:
        """检查配置文件是否存在"""
        return self.config_path.exists()
