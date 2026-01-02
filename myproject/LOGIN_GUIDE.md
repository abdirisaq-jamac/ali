# 🔐 Django EMS - Login Information

## ✅ Superuser Created Successfully!

Your Django Employee Management System is **RUNNING** and ready to use!

---

## 🌐 Access URLs

### 1. **Dashboard (Main Application)**
**URL**: http://127.0.0.1:8000/
- This will redirect to login if not authenticated
- After login, you'll see the modern dashboard

### 2. **Admin Panel**
**URL**: http://127.0.0.1:8000/admin/
- Full Django administration interface
- Manage employees, attendance, users, etc.

---

## 🔑 Login Credentials

### Superuser Account
```
Username: admin
Password: admin123
Email: admin@ministry.gov.so
```

**Important**: Change this password in production!

---

## 📖 How to Login

### Method 1: Access Dashboard Directly
1. Open your browser
2. Go to: http://127.0.0.1:8000/
3. You'll be redirected to: http://127.0.0.1:8000/admin/login/?next=/
4. Enter username: **admin**
5. Enter password: **admin123**
6. Click "Log in"
7. You'll be redirected to the beautiful dashboard!

### Method 2: Access Admin Panel
1. Open your browser
2. Go to: http://127.0.0.1:8000/admin/
3. Enter username: **admin**
4. Enter password: **admin123**
5. Click "Log in"
6. You'll see the Django admin interface

---

## 🚀 Server Status

✅ **Server is RUNNING**
- Command: `python manage.py runserver`
- Location: `c:\Users\abdirisaq\Documents\django\myproject`
- Access at: **http://127.0.0.1:8000/**

### To Stop the Server:
Press `Ctrl + C` in the terminal window

### To Start the Server Again:
```bash
cd c:\Users\abdirisaq\Documents\django\myproject
python manage.py runserver
```

---

## 🎯 What You Can Do After Login

### Dashboard Features:
- ✅ View statistics (employees, attendance, gender breakdown)
- ✅ See recent employees and attendance records
- ✅ Quick action buttons for all major tasks

### Employee Management:
- ✅ Add new employees with photos
- ✅ View all employees
- ✅ Edit employee information
- ✅ Delete employees
- ✅ Search and filter

### Attendance Management:
- ✅ Record daily attendance
- ✅ Choose status (Present, Late, Absent)
- ✅ Enter time in/out manually
- ✅ Auto-calculate hours (4-hour workday)
- ✅ View and edit attendance records

### Reports:
- ✅ Generate filtered reports
- ✅ Export to PDF
- ✅ Export to Excel
- ✅ Filter by employee, date range, status

### Profile:
- ✅ Manage your user profile
- ✅ Upload profile picture
- ✅ Link to employee record

---

## 🔧 Additional User Management

### Create More Users (via Admin Panel):
1. Login to admin panel: http://127.0.0.1:8000/admin/
2. Click on "Users"
3. Click "Add User" button
4. Fill in username and password
5. Save
6. Edit user to add more details and permissions

### Or Create Superuser (via Command Line):
```bash
cd c:\Users\abdirisaq\Documents\django\myproject
python manage.py createsuperuser
```
Then follow the prompts to enter username, email, and password.

---

## 🎨 What You'll See After Login

### Beautiful Dashboard with:
- **Statistics Cards**: Animated cards showing key metrics
- **Gender Distribution**: Visual breakdown of male/female employees
- **Education Levels**: Distribution chart
- **Recent Activity**: Latest employees and attendance
- **Quick Actions**: Fast access buttons
- **Modern UI**: Gradients, animations, responsive design

### Navigation Menu:
- 🏠 **Dashboard** - Overview and statistics
- 👥 **Employees** - Employee management
- 📅 **Attendance** - Attendance tracking
- 📊 **Reports** - Generate and export reports
- 👤 **Profile** - Your user profile
- 🚪 **Logout** - Sign out

---

## ⚠️ Important Notes

1. **Login Required**: All pages require login (using `@login_required` decorator)
2. **Session Management**: You'll stay logged in until you logout or close the browser
3. **Security**: In production, change the default password and enable HTTPS
4. **Database**: Currently using SQLite (file: `db.sqlite3`)

---

## 🐛 Troubleshooting

### Can't Access the Site?
1. Check if server is running
2. Open terminal and run: `python manage.py runserver`
3. Verify the URL: http://127.0.0.1:8000/

### Login Not Working?
1. Verify credentials:
   - Username: `admin`
   - Password: `admin123`
2. Check database exists: `db.sqlite3` file should be in project root
3. Try recreating superuser: `python create_superuser.py`

### Server Errors?
1. Check terminal for error messages
2. Verify migrations are applied: `python manage.py migrate`
3. Check static files: `python manage.py collectstatic`

---

## 📞 Quick Reference

| Item | Value |
|------|-------|
| **Dashboard URL** | http://127.0.0.1:8000/ |
| **Admin URL** | http://127.0.0.1:8000/admin/ |
| **Username** | admin |
| **Password** | admin123 |
| **Project Path** | c:\Users\abdirisaq\Documents\django\myproject |
| **Start Server** | `python manage.py runserver` |
| **Stop Server** | Press `Ctrl + C` |

---

## ✅ Next Steps

1. **✅ Login**: Use the credentials above
2. **✅ Add Employees**: Go to Employees → Add New  
3. **✅ Record Attendance**: Go to Attendance → Record Attendance
4. **✅ Generate Reports**: Go to Reports → Filter and Export
5. **✅ Customize Profile**: Go to Profile → Update Information

---

**🎉 Your system is ready! Login and start managing employees!**

**Ministry of Public Works and Housing**  
**Puntland, Somalia**
