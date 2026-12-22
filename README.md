# SecureDevOps

## Secure Application Development, Vulnerability Assessment & Continuous Security Monitoring Platform

**SecureDevOps** is a full-stack web application security project that demonstrates secure software development, vulnerability assessment, security remediation, automated testing, and CI/CD security integration.

The platform is built around a Team Workspace and Document Management Portal, where users can securely manage workspaces, collaborate through role-based permissions, and upload, download, and delete documents.

## 1. Project Objectives

- Develop a secure full-stack web application.
- Implement authentication and authorization.
- Enforce role-based access control (RBAC).
- Secure document upload and download operations.
- Identify and remediate application security weaknesses.
- Perform automated security and dependency scanning.
- Integrate security testing into CI/CD workflows.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT |
| Password Security | pwdlib |
| API Testing | Pytest |
| Code Security | Bandit |
| Backend Dependency Scanning | pip-audit |
| Frontend Dependency Scanning | npm audit |
| Frontend Linting | Oxlint |
| CI/CD | GitHub Actions |
| Version Control | Git and GitHub |

## 3. Implemented Features

### 3.1 User Authentication
- User registration and login.
- Secure password hashing.
- JWT-based authentication.
- Protected API endpoints.
- Authenticated user profile access.

### 3.2 Role-Based Access Control
- Admin and regular user roles.
- Workspace owner, editor, and viewer permissions.
- Authorization checks for workspace operations.
- Restricted document operations based on membership roles.

### 3.3 Workspace Management
- Create and manage team workspaces.
- Manage workspace membership.
- Assign member roles.
- Restrict unauthorized workspace operations.

### 3.4 Secure Document Management
- Document upload and download.
- Document deletion.
- File size restrictions (5 MB).
- Allowed content-type validation.
- File signature validation.
- Workspace-based document access control.

### 3.5 Application Security
- SQL injection-related input testing.
- Authentication and authorization testing.
- Password security.
- File upload validation.
- Access control testing.
- Error handling and database transaction testing.

## 4. Security Testing and Validation

The project includes automated security testing and vulnerability assessment.

| Security Tool | Purpose |
|---|---|
| Pytest | Backend functional and security tests |
| Bandit | Python source-code security analysis |
| pip-audit | Python dependency vulnerability scanning |
| npm audit | Frontend dependency vulnerability scanning |
| Oxlint | Frontend code quality checks |

### Current Security Validation Results

- Backend automated tests: 44 passed locally.
- Bandit: No issues identified.
- pip-audit: No known vulnerabilities found.
- npm audit: 0 vulnerabilities.
- Frontend production build: Successful.

## 5. CI/CD Security Pipeline

GitHub Actions is integrated to automate testing and security checks whenever code is pushed to the master branch or a pull request is created.

The pipeline contains three jobs:

**Backend Tests**
- Install Python dependencies.
- Execute automated pytest test suite.

**Backend Security Scanning**
- Run Bandit.
- Run pip-audit.

**Frontend Quality and Security**
- Install dependencies.
- Run npm audit.
- Run Oxlint.
- Build the React application.

Latest verified GitHub Actions run: All three jobs passed.

## 6. Project Structure

```text
SecureDevOps/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── security/
│   ├── tests/
│   ├── uploads/
│   ├── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── security/
│   └── reports/
│
├── documentation/
│
├── .github/
│   └── workflows/
│       └── security-pipeline.yml
│
└── README.md
```

## 7. Running the Project Locally

### Backend Setup

```bash
cd backend
python -m venv venv
```

Activate the virtual environment and install dependencies:

```bash
pip install -r requirements.txt
```

Configure the required environment variables in a `.env` file:

```env
DATABASE_URL=your_postgresql_connection_url
SECRET_KEY=your_secure_secret_key
```

Start the backend:

```bash
uvicorn main:app --reload
```

Backend API documentation:

```text
http://127.0.0.1:8000/docs
```

### Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the frontend using the local URL displayed by Vite.

## 8. Automated Testing

Run backend tests:

```bash
cd backend
python -m pytest tests/ -v
```

Run Bandit:

```bash
bandit -r app -ll
```

Run dependency vulnerability scanning:

```bash
pip-audit -r requirements.txt
```

Run frontend checks:

```bash
cd frontend
npm audit --audit-level=high
npm run lint
npm run build
```

## 9. Project Development Status

**Implemented:**
- Full-stack application development.
- PostgreSQL database integration.
- Authentication and JWT authorization.
- Role-based access control.
- Secure document management.
- Backend automated testing.
- Backend security scanning.
- Frontend dependency auditing.
- GitHub Actions CI security pipeline.

**Potential future enhancements:**
- OWASP ZAP dynamic application security testing.
- Docker-based deployment.
- Advanced application security monitoring.
- Security dashboard and reporting enhancements.

## 10. Project Goal

The goal of SecureDevOps is to demonstrate practical knowledge of full-stack application development, secure coding practices, vulnerability assessment, security remediation, automated testing, and DevSecOps CI/CD integration through a working application.

**Repository:** https://github.com/nareshkalyan/SecureDevOps