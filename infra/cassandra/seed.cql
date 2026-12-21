USE smart_city;

-- Sensor registry for 5 Tunis neighborhoods (static coordinates for map/demo)
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Centre Ville', 'CV-001', 36.8008, 10.1800, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Centre Ville', 'CV-002', 36.7985, 10.1865, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Centre Ville', 'CV-003', 36.8025, 10.1755, 'active');

INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'La Marsa', 'LM-001', 36.8782, 10.3247, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'La Marsa', 'LM-002', 36.8896, 10.3223, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'La Marsa', 'LM-003', 36.8624, 10.3391, 'active');

INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Ariana', 'AR-001', 36.8665, 10.1647, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Ariana', 'AR-002', 36.8604, 10.1931, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Ariana', 'AR-003', 36.8748, 10.1499, 'active');

INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Carthage', 'CT-001', 36.8528, 10.3233, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Carthage', 'CT-002', 36.8625, 10.3317, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'Carthage', 'CT-003', 36.8417, 10.3208, 'active');

INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'El Manar', 'EM-001', 36.8333, 10.1481, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'El Manar', 'EM-002', 36.8295, 10.1567, 'active');
INSERT INTO sensors (city, neighborhood, sensor_id, latitude, longitude, status) VALUES ('Tunis', 'El Manar', 'EM-003', 36.8389, 10.1412, 'active');
