# SOA_Project
Alaa Fathy-20231025
Habiba Fadl-20240807
Abdullah Ibrahim-20230223
Nour Mohamed-20240813
Eyad Mohamed-20230075
Ahmed Waleed-20230039

## Run
Work As mysql-connector-python وكتابة SQL يدوية عبر schema.sql وsample_data.sql
1. MySQL: run `database/schema.sql`, then `database/sample_data.sql` (change the `clinic_user` password, and user for every member).
2. Each service:
   ```
   cd services/doctor && pip install -r 
    flask
    mysql-connector-python
    requests
    werkzeug
    && python app.py
   ```
   Do it for `doctor` (5002), `billing` (5003), `patient` (5004), `appointment` (5001), `notification` (5005).
3. Check `http://localhost:500X/health` for each.

