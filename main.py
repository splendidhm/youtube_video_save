"""
YouTube 동영상 다운로더 메인 진입점

애플리케이션을 시작하고 GUI를 실행합니다.
"""

import sys
import os
import subprocess
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def check_and_install_requirements():
    """
    필수 패키지 설치 확인 및 안내
    
    Returns:
        bool: 모든 패키지가 설치되어 있으면 True
    """
    required_packages = {
        'yt_dlp': 'yt-dlp',
        'PyQt5': 'PyQt5',
        'requests': 'requests'
    }
    
    missing_packages = []
    
    for module_name, package_name in required_packages.items():
        try:
            __import__(module_name)
        except ImportError:
            missing_packages.append(package_name)
    
    if missing_packages:
        print("\n" + "=" * 60)
        print("필수 패키지가 설치되지 않았습니다.")
        print("=" * 60)
        print(f"누락된 패키지: {', '.join(missing_packages)}")
        print("\n다음 명령어로 패키지를 설치해주세요:")
        print(f"pip install {' '.join(missing_packages)}")
        print("\n또는 requirements.txt를 사용하여 설치:")
        print("pip install -r requirements.txt")
        print("=" * 60 + "\n")
        
        # 자동 설치 시도 여부 확인
        try:
            response = input("지금 자동으로 설치하시겠습니까? (y/n): ").strip().lower()
            if response == 'y':
                print("\n패키지 설치 중...")
                try:
                    subprocess.check_call([
                        sys.executable, '-m', 'pip', 'install'
                    ] + missing_packages)
                    print("패키지 설치가 완료되었습니다.\n")
                    return True
                except subprocess.CalledProcessError as e:
                    print(f"패키지 설치 중 오류가 발생했습니다: {e}")
                    print("수동으로 설치해주세요.\n")
                    return False
            else:
                return False
        except (KeyboardInterrupt, EOFError):
            print("\n설치가 취소되었습니다.\n")
            return False
    
    return True


def main():
    """
    애플리케이션 메인 함수
    
    GUI 애플리케이션을 시작합니다.
    """
    try:
        # 필수 패키지 확인
        if not check_and_install_requirements():
            print("필수 패키지를 설치한 후 다시 실행해주세요.")
            sys.exit(1)
        
        # 패키지 확인 후 import
        from utils.logger import get_logger
        from ui.app_ui import create_app
        
        logger = get_logger()
        
        logger.info("=" * 50)
        logger.info("YouTube 동영상 다운로더 시작")
        logger.info("=" * 50)
        
        # 법적 고지
        print("\n" + "=" * 60)
        print("중요: 법적 고지")
        print("=" * 60)
        print("이 프로그램은 다음 경우에만 사용할 수 있습니다:")
        print("1. Creative Commons 라이선스 콘텐츠")
        print("2. 본인이 소유한 콘텐츠")
        print("3. 저작권자의 명시적 허가를 받은 콘텐츠")
        print("\nYouTube 서비스 약관 및 저작권법을 준수해야 합니다.")
        print("=" * 60 + "\n")
        
        # GUI 애플리케이션 시작
        app, window = create_app()
        sys.exit(app.exec_())
        
    except ImportError as e:
        print(f"\n모듈 import 오류: {e}")
        print("필수 패키지가 설치되지 않았습니다.")
        print("다음 명령어로 설치해주세요: pip install -r requirements.txt")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n프로그램이 중단되었습니다.")
        sys.exit(0)
    except Exception as e:
        print(f"\n치명적 오류가 발생했습니다: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
