INSERT INTO students (student_id, name, branch, cgpa, skills) VALUES
(1, 'Aarav Sharma', 'CSE', 9.10, 'Python, SQL, ML'),
(2, 'Diya Mehta', 'CSE', 8.80, 'Java, Spring, DSA'),
(3, 'Kabir Rao', 'CSE', 8.40, 'Data Engineering, Spark'),
(4, 'Ananya Iyer', 'ECE', 8.70, 'Embedded Systems, C++'),
(5, 'Rohan Gupta', 'ECE', 8.20, 'VLSI, Python'),
(6, 'Meera Nair', 'IT', 8.95, 'Cloud, DevOps, SQL'),
(7, 'Vivaan Das', 'IT', 8.10, 'React, Node.js'),
(8, 'Sara Khan', 'ME', 7.90, 'CAD, Analytics'),
(9, 'Arjun Sen', 'CSE', 9.30, 'AI, NLP, Python'),
(10, 'Ishita Roy', 'ECE', 8.00, 'IoT, Signals')
ON CONFLICT (student_id) DO NOTHING;

INSERT INTO companies (company_id, company_name, package) VALUES
(1, 'Google', 42.00),
(2, 'Microsoft', 38.00),
(3, 'Amazon', 32.00),
(4, 'TCS Digital', 12.00),
(5, 'Infosys', 9.50),
(6, 'Qualcomm', 28.00),
(7, 'Deloitte', 14.00)
ON CONFLICT (company_id) DO NOTHING;

INSERT INTO placements (placement_id, student_id, company_id, year) VALUES
(1, 1, 1, 2025),
(2, 2, 2, 2025),
(3, 3, 3, 2025),
(4, 4, 6, 2025),
(5, 5, 7, 2025),
(6, 6, 2, 2025),
(7, 7, 4, 2025),
(8, 8, 5, 2025),
(9, 9, 1, 2024),
(10, 10, 6, 2024),
(11, 9, 2, 2025)
ON CONFLICT (placement_id) DO NOTHING;

SELECT setval('students_student_id_seq', (SELECT MAX(student_id) FROM students));
SELECT setval('companies_company_id_seq', (SELECT MAX(company_id) FROM companies));
SELECT setval('placements_placement_id_seq', (SELECT MAX(placement_id) FROM placements));
