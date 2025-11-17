from setuptools import setup, find_packages

# Ler dependências do requirements.txt
with open('requirements.txt', 'r', encoding='utf-8') as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith('#')]

# Ler o README para descrição longa
with open('README.md', 'r', encoding='utf-8') as f:
    long_description = f.read()

setup(
    name="integra",
    version="0.1.0",
    description="Pacote core para automações de integração entre sistemas governamentais",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Marco Aurélio da Silva (Mr. M)",
    author_email="thelemarco@gmail.com",
    packages=find_packages(exclude=['tests', 'docs']),
    install_requires=requirements,
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    keywords="automacao integracao sei siape governo",
)