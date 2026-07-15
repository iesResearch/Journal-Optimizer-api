"""
國家代碼映射表
用於統一不同數據源的國家代碼格式
"""

# 國家代碼映射：全名 -> ISO 代碼
COUNTRY_NAME_TO_ISO = {
    'USA': 'US',
    'UK': 'GB', 
    'Germany': 'DE',
    'Italy': 'IT',
    # 其他可能需要的映射
    'United States': 'US',
    'United Kingdom': 'GB',
    'Deutschland': 'DE',
    'Italia': 'IT',
}

# ISO 代碼 -> 全名（反向映射）
ISO_TO_COUNTRY_NAME = {v: k for k, v in COUNTRY_NAME_TO_ISO.items()}

def normalize_country_code(country_code: str) -> str:
    """
    標準化國家代碼為 ISO 格式
    """
    if not country_code:
        return None
    
    # 如果已經是 ISO 代碼格式（2個字母），直接返回
    if len(country_code) == 2 and country_code.isupper():
        return country_code
    
    # 如果是全名，轉換為 ISO 代碼
    return COUNTRY_NAME_TO_ISO.get(country_code, country_code)

def get_display_name(country_code: str) -> str:
    """
    獲取國家的顯示名稱（優先使用 ISO 代碼）
    """
    if not country_code:
        return None
    
    # 如果是 ISO 代碼，直接返回
    if len(country_code) == 2 and country_code.isupper():
        return country_code
    
    # 如果是全名，轉換為 ISO 代碼
    return COUNTRY_NAME_TO_ISO.get(country_code, country_code)
