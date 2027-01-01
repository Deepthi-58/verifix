CREATE TABLE teachers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    mentor_id INTEGER REFERENCES teachers(id)  -- NULL if the teacher has no mentor
);
CREATE TABLE students (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    year INTEGER NOT NULL  -- 1, 2 or 3
);
CREATE TABLE courses (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    teacher_id INTEGER NOT NULL REFERENCES teachers(id),
    credits INTEGER NOT NULL
);
CREATE TABLE enrollments (
    student_id INTEGER NOT NULL REFERENCES students(id),
    course_id INTEGER NOT NULL REFERENCES courses(id),
    grade INTEGER,  -- 0 to 100, NULL while the course is still running
    PRIMARY KEY (student_id, course_id)
);

INSERT INTO teachers VALUES
(1, 'Dr. Moreau', NULL),
(2, 'Dr. Banerjee', NULL),
(3, 'Dr. Cole', 2),
(4, 'Dr. Novak', 3),
(5, 'Dr. Reddy', 2),
(6, 'Dr. Gupta', 4),
(7, 'Dr. Fischer', 4);

INSERT INTO students VALUES
(1, 'Priya Nair', 3),
(2, 'Hugo Silva', 3),
(3, 'Asha Rao', 2),
(4, 'Mira Patel', 3),
(5, 'Omar Haddad', 2),
(6, 'Dev Mehta', 2),
(7, 'Elif Kaya', 2),
(8, 'Tara Singh', 1),
(9, 'Rosa Vega', 2),
(10, 'Uma Das', 3),
(11, 'Noor Aziz', 3),
(12, 'Quinn Doyle', 2),
(13, 'Victor Hugo', 3),
(14, 'Kavya Iyer', 3),
(15, 'Sam Okoro', 1),
(16, 'Yara Nasser', 2),
(17, 'Grace Lin', 2),
(18, 'Ines Costa', 2),
(19, 'Jonas Berg', 3),
(20, 'Femi Ade', 3),
(21, 'Liam Walsh', 2),
(22, 'Wen Zhao', 3),
(23, 'Chloe Martin', 2),
(24, 'Ben Carter', 2);

INSERT INTO courses VALUES
(1, 'Economics', 3, 6),
(2, 'History', 5, 6),
(3, 'French', 4, 4),
(4, 'Poetry', 2, 4),
(5, 'Geometry', 2, 6),
(6, 'Algebra', 3, 4),
(7, 'Biology', 3, 4),
(8, 'Databases', 5, 6),
(9, 'Chemistry', 5, 6),
(10, 'Statistics', 5, 6);

INSERT INTO enrollments VALUES
(1, 3, 78),
(1, 4, 52),
(1, 5, 67),
(1, 7, 88),
(2, 1, 49),
(2, 7, 46),
(3, 5, 40),
(4, 4, NULL),
(5, 7, 41),
(5, 9, 58),
(6, 1, 44),
(6, 2, 82),
(7, 1, NULL),
(8, 8, 50),
(9, 1, NULL),
(9, 8, 94),
(10, 2, NULL),
(11, 3, 75),
(11, 4, 38),
(11, 7, 46),
(12, 1, 49),
(12, 9, 97),
(14, 1, 66),
(14, 4, 39),
(14, 9, NULL),
(15, 3, NULL),
(16, 6, 55),
(17, 1, 66),
(17, 9, 40),
(19, 1, 89),
(19, 2, NULL),
(19, 5, 81),
(19, 8, 35),
(20, 3, NULL),
(20, 5, NULL),
(20, 6, 47),
(21, 2, NULL),
(21, 9, 48),
(23, 1, 83),
(23, 8, NULL),
(24, 8, 100);
