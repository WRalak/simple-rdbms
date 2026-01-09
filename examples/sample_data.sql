-- Sample database for Simple RDBMS

-- Create users table
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username STRING NOT NULL UNIQUE,
    email STRING NOT NULL UNIQUE,
    full_name STRING,
    age INTEGER,
    active BOOLEAN DEFAULT true,
    created_at DATETIME
);

-- Create posts table
CREATE TABLE posts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title STRING NOT NULL,
    content TEXT,
    published BOOLEAN DEFAULT false,
    created_at DATETIME,
    updated_at DATETIME
);

-- Create comments table
CREATE TABLE comments (
    id INTEGER PRIMARY KEY,
    post_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    created_at DATETIME
);

-- Insert sample users
INSERT INTO users VALUES 
    (1, 'alice', 'alice@example.com', 'Alice Johnson', 28, true, '2023-01-15 10:30:00'),
    (2, 'bob', 'bob@example.com', 'Bob Smith', 35, true, '2023-02-20 14:15:00'),
    (3, 'charlie', 'charlie@example.com', 'Charlie Brown', 42, false, '2023-03-10 09:45:00'),
    (4, 'diana', 'diana@example.com', 'Diana Prince', 31, true, '2023-04-05 16:20:00'),
    (5, 'edward', 'edward@example.com', 'Edward Norton', 26, true, '2023-05-12 11:10:00');

-- Insert sample posts
INSERT INTO posts VALUES 
    (1, 1, 'My First Post', 'This is the content of my first post.', true, '2023-06-01 08:00:00', '2023-06-01 08:00:00'),
    (2, 1, 'Learning SQL', 'SQL is a powerful language for databases.', true, '2023-06-02 10:30:00', '2023-06-02 10:30:00'),
    (3, 2, 'Database Design', 'Tips for designing efficient databases.', true, '2023-06-03 14:45:00', '2023-06-03 14:45:00'),
    (4, 3, 'Python Programming', 'How to use Python with databases.', false, '2023-06-04 09:15:00', '2023-06-04 09:15:00'),
    (5, 4, 'Web Development', 'Building web applications with Flask.', true, '2023-06-05 16:20:00', '2023-06-05 16:20:00');

-- Insert sample comments
INSERT INTO comments VALUES 
    (1, 1, 2, 'Great first post!', '2023-06-01 09:00:00'),
    (2, 1, 3, 'Welcome to blogging!', '2023-06-01 10:30:00'),
    (3, 2, 4, 'SQL is indeed powerful.', '2023-06-02 11:45:00'),
    (4, 3, 1, 'Thanks for the database tips!', '2023-06-03 16:20:00'),
    (5, 5, 2, 'Looking forward to the Flask tutorial.', '2023-06-05 17:30:00');

-- Sample queries

-- Select all active users
SELECT * FROM users WHERE active = true ORDER BY created_at DESC;

-- Select posts with user information
SELECT 
    p.id as post_id,
    p.title,
    p.created_at,
    u.username,
    u.full_name
FROM posts p
INNER JOIN users u ON p.user_id = u.id
WHERE p.published = true
ORDER BY p.created_at DESC;

-- Count posts per user
SELECT 
    u.username,
    COUNT(p.id) as post_count
FROM users u
LEFT JOIN posts p ON u.id = p.user_id
GROUP BY u.id, u.username
ORDER BY post_count DESC;