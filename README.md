# Huddle

A full-stack application combining React for the frontend and Django for the backend.

## Project Overview

This project consists of:

- **Frontend**: React application
- **Backend**: Django REST API

## Prerequisites

Before you begin, ensure you have the following installed:

- Node.js (v14 or higher)
- Python (v3.8 or higher)
- pip
- npm or yarn

## Installation

### Backend Setup (Django)

1. Navigate to the backend directory:

   ```bash
   cd backend
   ```

2. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

3. Activate the virtual environment:
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Run migrations:

   ```bash
   python manage.py migrate
   ```

6. Start the Django development server:
   ```bash
   python manage.py runserver
   ```

The backend will be available at `http://localhost:8000`

### Frontend Setup (React)

1. Navigate to the frontend directory:

   ```bash
   cd frontend
   ```

2. Install dependencies:

   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```

The frontend will be available at `http://localhost:3000`

## Project Structure

```
Huddle/
├── backend/              # Django application
│   ├── manage.py
│   ├── requirements.txt
│   └── ...
├── frontend/             # React application
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── ...
└── README.md
```

## Available Scripts

### Backend

- `python manage.py runserver` - Start development server
- `python manage.py migrate` - Apply database migrations
- `python manage.py createsuperuser` - Create admin user
- `python manage.py test` - Run tests

### Frontend

- `npm start` - Start development server
- `npm build` - Build for production
- `npm test` - Run tests
- `npm eject` - Eject from create-react-app (one-way operation)

## Technologies Used

### Frontend

- React
- React Router
- Axios (for API calls)
- CSS/Tailwind CSS (or your preferred styling)

### Backend

- Django
- Django REST Framework
- PostgreSQL/SQLite (database)

## Contributing

1. Create a new branch: `git checkout -b feature/your-feature-name`
2. Commit your changes: `git commit -m 'Add some feature'`
3. Push to the branch: `git push origin feature/your-feature-name`
4. Open a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support, please open an issue on the repository or contact the development team.
