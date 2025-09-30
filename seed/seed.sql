-- seed.sql (no orgs)

-- Users (Asha has parent+vet; active role set to parent)
INSERT INTO users (id, phone, email, name, active_role) VALUES
  (1, '09840185469', 'asha@example.com',         'Asha Rao',       'parent'),
  (2, '9876543210',  'krish@example.com',        'Krish Malhotra', NULL),
  (3, '9123456780',  'meera.shah@pawsclinic.com','Dr. Meera Shah', 'vet')
ON CONFLICT (id) DO NOTHING;

-- Roles
INSERT INTO user_roles (user_id, role) VALUES
  (1, 'parent'),
  (1, 'vet'),
  (2, 'parent'),
  (3, 'vet')
ON CONFLICT DO NOTHING;

-- Pets (Asha has two)
INSERT INTO pets (user_id, name, breed, gender, vaccine_status, rewards, picture_uri, dob) VALUES
  (1, 'Bruno', 'Labrador', 'male', 'up_to_date', 'Best Boi', 'https://picsum.photos/seed/bruno/200', '2022-06-15'),
  (1, 'Misty', 'Persian Cat', 'female', 'due', 'Cutest Napper', 'https://picsum.photos/seed/misty/200', '2021-09-01')
ON CONFLICT DO NOTHING;

INSERT INTO user_roles (user_id, role)
SELECT 1, 'vet'
WHERE NOT EXISTS (SELECT 1 FROM user_roles WHERE user_id=1 AND role='vet');

INSERT INTO user_roles (user_id, role)
SELECT 3, 'vet'
WHERE NOT EXISTS (SELECT 1 FROM user_roles WHERE user_id=3 AND role='vet');

-- Vet profiles for those users
INSERT INTO vet_profiles (
  user_id, legal_name, display_name, business_email, billing_email, billing_address,
  gstin, pan, qualifications, license_no, experience_years, specialties,
  visit_in_clinic, visit_video, fee_in_clinic, fee_video, slot_minutes
) VALUES
  (1, 'Paws Care LLP', 'Dr. Asha Rao', 'billing@pawscare.in', NULL,
     '42, 2nd Main Rd\nAdyar\nChennai 600020', '33AAAAA0000A1Z5', NULL,
     'BVSc & AH', 'TN-VA-001', 5, '["dermatology","wellness"]',
     TRUE, TRUE, 600, 500, 15),
  (3, 'Paws Clinic', 'Dr. Meera Shah', 'accounts@pawsclinic.com', 'billing@pawsclinic.com',
     '8, Lake View\nVastrapur\nAhmedabad 380015', '24BBBBB1111B2Z6', 'ABCDE1234F',
     'BVSc & AH, MVSc (Surgery)', 'GJ-VA-9876', 12, '["surgery","orthopedics"]',
     TRUE, TRUE, 800, 700, 15)
ON CONFLICT (user_id) DO NOTHING;

-- Locations
INSERT INTO vet_locations (user_id, name, line1, line2, city, lat, lng, hours, is_primary) VALUES
  (1, 'Paws Care – Adyar', '42, 2nd Main Rd', 'LB Rd', 'Chennai', 13.0001, 80.2663, 'Mon–Sat 09:00–18:00', TRUE),
  (3, 'Paws Clinic – Vastrapur', '8 Lake View', NULL, 'Ahmedabad', 23.0356, 72.5293, 'Mon–Sat 10:00–19:00', TRUE)
ON CONFLICT DO NOTHING;


-- Sync sequences to current max IDs after seeding
SELECT setval(pg_get_serial_sequence('users','id'),      COALESCE((SELECT MAX(id) FROM users),0)+1, false);
SELECT setval(pg_get_serial_sequence('user_roles','id'), COALESCE((SELECT MAX(id) FROM user_roles),0)+1, false);
SELECT setval(pg_get_serial_sequence('pets','id'),       COALESCE((SELECT MAX(id) FROM pets),0)+1, false);