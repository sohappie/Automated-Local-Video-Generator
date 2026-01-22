"""
Setup Validation Script
Checks if everything is configured correctly before first run
"""

import os
import sys
from colorama import init, Fore, Style

init()

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"{Fore.GREEN}✓{Style.RESET_ALL} Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"{Fore.RED}✗{Style.RESET_ALL} Python 3.8+ required, found {version.major}.{version.minor}")
        return False

def check_env_file():
    """Check if .env file exists"""
    if os.path.exists('.env'):
        print(f"{Fore.GREEN}✓{Style.RESET_ALL} .env file exists")
        return True
    else:
        print(f"{Fore.YELLOW}⚠{Style.RESET_ALL} .env file not found")
        print(f"  Run: {Fore.CYAN}Copy-Item .env.example .env{Style.RESET_ALL}")
        return False

def check_api_keys():
    """Check if API keys are configured"""
    from dotenv import load_dotenv
    load_dotenv()
    
    keys = {
        'NEWSAPI_KEY': os.getenv('NEWSAPI_KEY'),
        'PEXELS_API_KEY': os.getenv('PEXELS_API_KEY'),
        'UNSPLASH_ACCESS_KEY': os.getenv('UNSPLASH_ACCESS_KEY'),
    }
    
    print("\nAPI Keys:")
    has_any = False
    
    for key_name, key_value in keys.items():
        if key_value and key_value != f'your_{key_name.lower()}_here':
            print(f"{Fore.GREEN}✓{Style.RESET_ALL} {key_name} configured")
            has_any = True
        else:
            status = "⚠" if key_name == "NEWSAPI_KEY" else "✗"
            color = Fore.YELLOW if key_name == "NEWSAPI_KEY" else Fore.RED
            print(f"{color}{status}{Style.RESET_ALL} {key_name} not configured")
    
    return has_any

def check_dependencies():
    """Check if required packages are installed"""
    required = [
        'requests',
        'openai',
        'sentence_transformers',
        'faiss',
        'moviepy',
        'edge_tts',
        'google.auth',
        'yaml',
        'feedparser'
    ]
    
    print("\nPython Packages:")
    all_installed = True
    
    for package in required:
        try:
            if package == 'yaml':
                __import__('yaml')
            elif package == 'google.auth':
                __import__('google.auth')
            else:
                __import__(package.replace('-', '_'))
            print(f"{Fore.GREEN}✓{Style.RESET_ALL} {package}")
        except ImportError:
            print(f"{Fore.RED}✗{Style.RESET_ALL} {package}")
            all_installed = False
    
    if not all_installed:
        print(f"\n  Run: {Fore.CYAN}pip install -r requirements.txt{Style.RESET_ALL}")
    
    return all_installed

def check_lmstudio():
    """Check if LMStudio is running"""
    import requests
    
    try:
        lmstudio_url = os.getenv('LMSTUDIO_API_BASE', 'http://localhost:1234')
        response = requests.get(f"{lmstudio_url}/v1/models", timeout=2)
        if response.status_code == 200:
            print(f"{Fore.GREEN}✓{Style.RESET_ALL} LMStudio is running")
            return True
        else:
            print(f"{Fore.YELLOW}⚠{Style.RESET_ALL} LMStudio responded with status {response.status_code}")
            return False
    except requests.exceptions.RequestException:
        print(f"{Fore.YELLOW}⚠{Style.RESET_ALL} LMStudio not running")
        print(f"  Start LMStudio and load a model")
        return False

def check_folders():
    """Check if required folders exist"""
    folders = ['data', 'output', 'src', 'credentials']
    
    print("\nFolders:")
    all_exist = True
    
    for folder in folders:
        if os.path.exists(folder):
            print(f"{Fore.GREEN}✓{Style.RESET_ALL} {folder}/")
        else:
            print(f"{Fore.RED}✗{Style.RESET_ALL} {folder}/")
            os.makedirs(folder, exist_ok=True)
            print(f"  Created {folder}/")
            all_exist = False
    
    return all_exist

def check_config():
    """Check if config.yaml exists"""
    if os.path.exists('config.yaml'):
        print(f"{Fore.GREEN}✓{Style.RESET_ALL} config.yaml exists")
        return True
    else:
        print(f"{Fore.RED}✗{Style.RESET_ALL} config.yaml not found")
        return False

def main():
    """Run all validation checks"""
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}YouTube Video Generator - Setup Validation{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
    
    checks = {
        'Python Version': check_python_version(),
        'Configuration File': check_config(),
        'Environment File': check_env_file(),
        'Required Folders': check_folders(),
    }
    
    # Optional checks
    print()
    checks['Dependencies'] = check_dependencies()
    
    print()
    checks['API Keys'] = check_api_keys()
    
    print()
    checks['LMStudio'] = check_lmstudio()
    
    # Summary
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print("Setup Status:")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
    
    critical = ['Python Version', 'Configuration File', 'Dependencies', 'Required Folders']
    optional = ['Environment File', 'API Keys', 'LMStudio']
    
    critical_passed = all(checks[k] for k in critical if k in checks)
    optional_passed = sum(checks[k] for k in optional if k in checks)
    
    if critical_passed:
        print(f"{Fore.GREEN}✓ Core Setup Complete{Style.RESET_ALL}")
    else:
        print(f"{Fore.RED}✗ Core Setup Incomplete{Style.RESET_ALL}")
        print(f"  Fix the issues above before proceeding")
    
    print(f"\nOptional: {optional_passed}/{len(optional)} ready")
    
    if checks.get('API Keys'):
        print(f"  {Fore.GREEN}✓ API keys configured{Style.RESET_ALL}")
    else:
        print(f"  {Fore.YELLOW}⚠ Configure API keys in .env file{Style.RESET_ALL}")
    
    if checks.get('LMStudio'):
        print(f"  {Fore.GREEN}✓ LMStudio ready{Style.RESET_ALL}")
    else:
        print(f"  {Fore.YELLOW}⚠ Start LMStudio with a model loaded{Style.RESET_ALL}")
    
    # Next steps
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print("Next Steps:")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
    
    if not checks.get('Dependencies'):
        print(f"1. Install dependencies:")
        print(f"   {Fore.CYAN}pip install -r requirements.txt{Style.RESET_ALL}\n")
    
    if not checks.get('Environment File') or not checks.get('API Keys'):
        print(f"2. Configure API keys:")
        print(f"   {Fore.CYAN}Copy-Item .env.example .env{Style.RESET_ALL}")
        print(f"   Then edit .env with your API keys\n")
    
    if not checks.get('LMStudio'):
        print(f"3. Start LMStudio:")
        print(f"   - Download from https://lmstudio.ai/")
        print(f"   - Load a model (e.g., Llama 3.2 3B)")
        print(f"   - Click 'Start Server'\n")
    
    if critical_passed and checks.get('API Keys') and checks.get('LMStudio'):
        print(f"{Fore.GREEN}🚀 Ready to generate videos!{Style.RESET_ALL}")
        print(f"\nRun: {Fore.CYAN}python main.py --test{Style.RESET_ALL}")
        print(f"Or:  {Fore.CYAN}python main.py --topic 'artificial intelligence'{Style.RESET_ALL}\n")
    else:
        print(f"Complete the steps above to get started.\n")


if __name__ == "__main__":
    main()
