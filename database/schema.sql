-- Student Result Management System — MySQL schema
-- Resume stack: PHP, MySQL, JavaScript, HTML, CSS.
-- The local demo (app.py) uses SQLite with the identical table design;
-- run this file in MySQL to use the production database instead.

CREATE DATABASE IF NOT EXISTS student_result_db;
USE student_result_db;

CREATE TABLE students (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    register_no VARCHAR(20)  NOT NULL UNIQUE,
    name        VARCHAR(100) NOT NULL,
    class_name  VARCHAR(50)  NOT NULL,
    email       VARCHAR(100),
    phone       VARCHAR(15),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE subjects (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    code      VARCHAR(10)  NOT NULL UNIQUE,
    name      VARCHAR(100) NOT NULL,
    max_marks INT NOT NULL DEFAULT 100
);

CREATE TABLE marks (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    student_id     INT NOT NULL,
    subject_id     INT NOT NULL,
    marks_obtained DECIMAL(5,2) NOT NULL,
    UNIQUE KEY uq_student_subject (student_id, subject_id),
    CONSTRAINT fk_marks_student FOREIGN KEY (student_id)
        REFERENCES students(id) ON DELETE CASCADE,
    CONSTRAINT fk_marks_subject FOREIGN KEY (subject_id)
        REFERENCES subjects(id) ON DELETE CASCADE
);

-- Seed data ---------------------------------------------------------------
INSERT INTO subjects (code, name, max_marks) VALUES
('CS101', 'Programming in Python', 100),
('CS102', 'Data Structures', 100),
('CS103', 'Database Management Systems', 100),
('CS104', 'Web Technology', 100),
('CS105', 'Operating Systems', 100);

INSERT INTO students (register_no, name, class_name, email, phone) VALUES
('23BCS001', 'Arun Kumar',    'III B.Sc. CS - A', 'arun@example.com',       '9876543210'),
('23BCS002', 'Priya Sharma',  'III B.Sc. CS - A', 'priya@example.com',      '9876543211'),
('23BCS003', 'Vishnu D',      'III B.Sc. CS - A', 'umavishnu005@gmail.com', '9787471190'),
('23BCS004', 'Meena Lakshmi', 'III B.Sc. CS - A', 'meena@example.com',      '9876543213'),
('23BCS005', 'Karthik Raja',  'III B.Sc. CS - A', 'karthik@example.com',    '9876543214');

INSERT INTO marks (student_id, subject_id, marks_obtained) VALUES
(1,1,78),(1,2,82),(1,3,75),(1,4,88),(1,5,71),
(2,1,95),(2,2,92),(2,3,97),(2,4,94),(2,5,90),
(3,1,88),(3,2,85),(3,3,90),(3,4,92),(3,5,84),
(4,1,62),(4,2,58),(4,3,65),(4,4,70),(4,5,55),
(5,1,45),(5,2,38),(5,3,52),(5,4,60),(5,5,41);

-- Example result query: total, percentage and pass/fail per student -------
-- SELECT s.register_no, s.name,
--        SUM(m.marks_obtained) AS total,
--        ROUND(SUM(m.marks_obtained) / SUM(sub.max_marks) * 100, 2) AS percentage,
--        CASE WHEN MIN(m.marks_obtained) >= 40 THEN 'PASS' ELSE 'FAIL' END AS status
-- FROM students s
-- JOIN marks m   ON m.student_id = s.id
-- JOIN subjects sub ON sub.id = m.subject_id
-- GROUP BY s.id
-- ORDER BY percentage DESC;
