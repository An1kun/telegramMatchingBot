class MessageWrapper:
    @staticmethod
    def not_implemented(raw_text: str = 'Ещё не реализовано'):
        return f'🚧 {raw_text} 🚧'
    
    @staticmethod
    def info(raw_text: str):
        return f'💁ℹ️ {raw_text}'

    @staticmethod
    def warning(raw_text: str):
        return f'⚠️ {raw_text}'
    
    @staticmethod
    def error(raw_text: str = 'Ошибка!'):
        return f'❗️ {raw_text} ❗️'
    
    @staticmethod
    def critical(raw_text: str = 'Ошибка!'):
        return f'‼️ {raw_text} ‼️'
