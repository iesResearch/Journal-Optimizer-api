#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
檢查 bcrypt 和 passlib 版本
用於診斷密碼驗證問題
"""

import sys

def check_bcrypt():
    """檢查 bcrypt 版本和屬性"""
    print("=" * 60)
    print("檢查 bcrypt 版本")
    print("=" * 60)
    
    try:
        import bcrypt
        print(f"✅ bcrypt 模組已導入")
        
        # 檢查版本
        try:
            version = bcrypt.__version__
            print(f"   bcrypt.__version__: {version}")
        except AttributeError:
            print("   ❌ bcrypt.__version__ 不存在")
        
        # 檢查 __about__ 屬性（bcrypt 4.0-4.x 有，5.0+ 可能沒有）
        try:
            about = bcrypt.__about__
            version_from_about = about.__version__
            print(f"   ✅ bcrypt.__about__.__version__: {version_from_about}")
        except AttributeError:
            # bcrypt 5.0+ 可能沒有 __about__，檢查版本號
            try:
                if hasattr(bcrypt, '__version__'):
                    ver = bcrypt.__version__
                    if ver.startswith('5.'):
                        print(f"   ⚠️  bcrypt 5.0+ 檢測到（可能與 passlib 1.7.4 不兼容）")
                        print(f"   建議降級到 bcrypt 4.1.2: uv pip install 'bcrypt>=4.0.0,<5.0.0'")
                    else:
                        print(f"   ⚠️  bcrypt.__about__ 不存在，但版本為 {ver}")
                else:
                    print("   ❌ bcrypt.__about__ 不存在（需要 bcrypt >= 4.0.0, <5.0.0）")
            except:
                print("   ❌ bcrypt.__about__ 不存在（需要 bcrypt >= 4.0.0, <5.0.0）")
        
        # 檢查其他重要屬性
        print(f"\n   bcrypt 模組屬性:")
        attrs = [attr for attr in dir(bcrypt) if not attr.startswith('_')]
        print(f"   主要屬性: {', '.join(attrs[:10])}")
        
        # 測試基本功能
        try:
            test_hash = bcrypt.hashpw(b"test", bcrypt.gensalt())
            print(f"   ✅ bcrypt.hashpw() 功能正常")
        except Exception as e:
            print(f"   ❌ bcrypt.hashpw() 測試失敗: {e}")
            
    except ImportError as e:
        print(f"❌ 無法導入 bcrypt: {e}")
        return False
    
    return True

def check_passlib():
    """檢查 passlib 版本和配置"""
    print("\n" + "=" * 60)
    print("檢查 passlib 版本")
    print("=" * 60)
    
    try:
        import passlib
        print(f"✅ passlib 模組已導入")
        
        try:
            version = passlib.__version__
            print(f"   passlib.__version__: {version}")
        except AttributeError:
            print("   ❌ passlib.__version__ 不存在")
        
        # 檢查 bcrypt handler
        try:
            from passlib.handlers import bcrypt as passlib_bcrypt
            print(f"   ✅ passlib.handlers.bcrypt 已導入")
            
            # 檢查 backend
            try:
                backend = passlib_bcrypt._get_backend()
                print(f"   ✅ bcrypt backend: {backend}")
            except Exception as e:
                print(f"   ⚠️  無法獲取 backend: {e}")
                
        except ImportError as e:
            print(f"   ❌ 無法導入 passlib.handlers.bcrypt: {e}")
            
    except ImportError as e:
        print(f"❌ 無法導入 passlib: {e}")
        return False
    
    return True

def check_cryptcontext():
    """檢查 CryptContext 配置"""
    print("\n" + "=" * 60)
    print("檢查 CryptContext 配置")
    print("=" * 60)
    
    try:
        from passlib.context import CryptContext
        
        try:
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
            print(f"✅ CryptContext 初始化成功")
            
            # 測試哈希
            try:
                test_hash = pwd_context.hash("test_password")
                print(f"   ✅ pwd_context.hash() 功能正常")
                
                # 測試驗證
                try:
                    result = pwd_context.verify("test_password", test_hash)
                    if result:
                        print(f"   ✅ pwd_context.verify() 功能正常")
                    else:
                        print(f"   ❌ pwd_context.verify() 驗證失敗")
                except Exception as e:
                    print(f"   ❌ pwd_context.verify() 錯誤: {e}")
                    
            except Exception as e:
                print(f"   ❌ pwd_context.hash() 錯誤: {e}")
                
        except Exception as e:
            print(f"❌ CryptContext 初始化失敗: {e}")
            import traceback
            traceback.print_exc()
            return False
            
    except ImportError as e:
        print(f"❌ 無法導入 CryptContext: {e}")
        return False
    
    return True

def check_python_version():
    """檢查 Python 版本"""
    print("\n" + "=" * 60)
    print("檢查 Python 版本")
    print("=" * 60)
    print(f"Python 版本: {sys.version}")
    print(f"Python 路徑: {sys.executable}")

def main():
    """主函數"""
    print("\n" + "=" * 60)
    print("bcrypt 和 passlib 版本檢查工具")
    print("=" * 60)
    
    check_python_version()
    
    bcrypt_ok = check_bcrypt()
    passlib_ok = check_passlib()
    context_ok = check_cryptcontext()
    
    print("\n" + "=" * 60)
    print("檢查結果總結")
    print("=" * 60)
    print(f"bcrypt: {'✅ 正常' if bcrypt_ok else '❌ 異常'}")
    print(f"passlib: {'✅ 正常' if passlib_ok else '❌ 異常'}")
    print(f"CryptContext: {'✅ 正常' if context_ok else '❌ 異常'}")
    
    if not (bcrypt_ok and passlib_ok and context_ok):
        print("\n⚠️  發現問題，建議執行以下命令修復：")
        print("   # 線上環境（使用 uv）")
        print("   uv pip uninstall -y bcrypt passlib")
        print("   uv pip install --no-cache-dir 'bcrypt>=4.0.0,<5.0.0' 'passlib[bcrypt]>=1.7.4'")
        print("")
        print("   # 本地環境（使用 pip）")
        print("   pip uninstall -y bcrypt passlib")
        print("   pip install --no-cache-dir 'bcrypt>=4.0.0,<5.0.0' 'passlib[bcrypt]>=1.7.4'")
        print("")
        print("   # 或使用修復腳本（線上）")
        print("   chmod +x fix_bcrypt_online.sh && ./fix_bcrypt_online.sh")
    else:
        print("\n✅ 所有檢查通過！")
    
    print("=" * 60)

if __name__ == "__main__":
    main()

