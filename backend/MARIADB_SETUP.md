# MariaDB 설정 가이드

## 데이터베이스 연결 설정

### 1. MariaDB 설치 (macOS)

```bash
# Homebrew로 설치
brew install mariadb

# MariaDB 시작
brew services start mariadb

# 또는 수동 시작
mysqld_safe --datadir=/usr/local/var/mysql &
```

### 2. 데이터베이스 및 사용자 생성

```bash
# MariaDB 접속
mysql -u root

# 데이터베이스 생성
CREATE DATABASE eum_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 사용자 생성 및 권한 부여
CREATE USER 'eum_user'@'localhost' IDENTIFIED BY 'eum_password';
GRANT ALL PRIVILEGES ON eum_db.* TO 'eum_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 3. 환경 변수 설정

`.env` 파일 생성 또는 수정:

```bash
# backend/.env 파일
DATABASE_URL=mysql+pymysql://eum_user:eum_password@localhost:3306/eum_db?charset=utf8mb4
OPENAI_API_KEY=your_openai_api_key_here
```

### 4. 의존성 설치

```bash
cd backend
pip3 install pymysql
```

### 5. 테이블 생성

```bash
# Alembic 마이그레이션 사용
alembic upgrade head

# 또는 Python으로 직접 생성
python3 -c "
from app.core.database import Base, engine
from app.models.policy import Policy
from app.models.user import User
Base.metadata.create_all(bind=engine)
print('✅ 테이블 생성 완료')
"
```

### 6. 연결 확인

```bash
# MariaDB 상태 확인
brew services list | grep mariadb

# 또는
mysql -u root -e "SHOW DATABASES;"
```

## 문제 해결

### 포트 확인
- MariaDB 기본 포트: 3306
- 포트 확인: `lsof -i :3306`

### 연결 에러 시
1. MariaDB 실행 상태 확인
2. DATABASE_URL 형식 확인
3. 사용자 권한 확인
4. 방화벽 설정 확인

