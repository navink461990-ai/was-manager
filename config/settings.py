"""
config/settings.py
Flask configuration classes for different environments.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'change-me-in-production')

    # Ansible
    ANSIBLE_PLAYBOOKS_DIR = os.environ.get(
        'ANSIBLE_PLAYBOOKS_DIR',
        os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ansible', 'playbooks')
    )
    ANSIBLE_INVENTORY = os.environ.get(
        'ANSIBLE_INVENTORY',
        os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ansible', 'inventory', 'hosts')
    )
    ANSIBLE_TIMEOUT = int(os.environ.get('ANSIBLE_TIMEOUT', 300))

    # WAS defaults
    WAS_BASE_DIR = os.environ.get('WAS_BASE_DIR', '/opt/IBM/WebSphere/AppServer')
    IHS_BASE_DIR = os.environ.get('IHS_BASE_DIR', '/opt/IBM/HTTPServer')
    TRUST_STORE_BASE = os.environ.get('TRUST_STORE_BASE', '/opt/IBM/WebSphere/AppServer/profiles')
    IMCL_PATH = os.environ.get('IMCL_PATH', '/opt/IBM/InstallationManager/eclipse/tools/imcl')

    # Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', '/var/log/was-manager/app.log')


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    LOG_LEVEL = 'DEBUG'


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}
