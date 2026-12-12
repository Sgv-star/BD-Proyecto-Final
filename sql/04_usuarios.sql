-- ============================================================================
-- CONTRASENAS DE LOS USUARIOS DEL SISTEMA (H23)
-- Los hashes se generaron con werkzeug.security.generate_password_hash
-- (scrypt); la aplicacion los verifica con check_password_hash. Ejecutar
-- DESPUES de 03_seed.sql.
-- ============================================================================

UPDATE usuario_sistema SET password_hash = 'scrypt:32768:8:1$P83XPGC30z0gjeSJ$b534d847d869afb23489eef8bbf31481f6ad4ae4c5de5f3ffdd807917c4661e6cf3383268a6191edece28e4f21b506a68bdd7516887ed23627e0afd9524a8674' WHERE username = 'direccion';
UPDATE usuario_sistema SET password_hash = 'scrypt:32768:8:1$khJYZwdrfTNunTPW$7e7fbe2fcab29eda7a8d09375d6ad02bb1a4fb3bd8bc331f449fcc4c117bd0ca9c034fecf53f07356a3ab82e895b5c1e38177721656df5408b93844b98f6f9c1' WHERE username = 'admin';
UPDATE usuario_sistema SET password_hash = 'scrypt:32768:8:1$X2POk0Bo97k23afC$672fd0235a5f4688fe6d6150f540998a93217cb458da3d03c629974bdf6df4240c2c399c308ca2228bbec6ba70136a4def85877448c9adba2e5a1e6baf66b297' WHERE username = 'recepcion';
