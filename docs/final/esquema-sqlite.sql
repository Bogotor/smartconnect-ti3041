-- Esquema extraído de SQLite migrado 0003; sin datos ni credenciales.
CREATE TABLE "auth_user" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "username" varchar(150) NOT NULL UNIQUE, "last_name" varchar(150) NOT NULL, "email" varchar(254) NOT NULL, "is_staff" bool NOT NULL, "is_active" bool NOT NULL, "date_joined" datetime NOT NULL, "first_name" varchar(150) NOT NULL);

CREATE TABLE "core_autorizacion" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "activa" bool NOT NULL, "persona_id" bigint NOT NULL REFERENCES "core_persona" ("id") DEFERRABLE INITIALLY DEFERRED, "punto_id" bigint NOT NULL REFERENCES "core_puntoacceso" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "autorizacion_unica" UNIQUE ("persona_id", "punto_id"));

CREATE TABLE "core_cambioduracion" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "anterior" integer unsigned NOT NULL CHECK ("anterior" >= 0), "nuevo" integer unsigned NOT NULL CHECK ("nuevo" >= 0), "fecha" datetime NOT NULL, "actor_id" integer NULL REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED, "terreno_id" bigint NOT NULL REFERENCES "core_terreno" ("id") DEFERRABLE INITIALLY DEFERRED, "invitacion_id" bigint NULL REFERENCES "core_invitacion" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "core_confirmacion" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "abierto" bool NOT NULL, "fecha" datetime NOT NULL, "detalle" varchar(200) NOT NULL, "intento_id" bigint NOT NULL REFERENCES "core_intento" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "core_credencial" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "uid" varchar(100) NOT NULL UNIQUE, "activa" bool NOT NULL, "persona_id" bigint NOT NULL REFERENCES "core_persona" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "core_dispositivo" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "nombre" varchar(100) NOT NULL, "clave_hash" varchar(256) NOT NULL, "activo" bool NOT NULL, "punto_id" bigint NOT NULL REFERENCES "core_puntoacceso" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "core_intento" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "identificador_recibido" varchar(100) NOT NULL, "medio" varchar(10) NOT NULL, "resultado" varchar(10) NOT NULL, "motivo" varchar(200) NOT NULL, "fecha" datetime NOT NULL, "credencial_id" bigint NULL REFERENCES "core_credencial" ("id") DEFERRABLE INITIALLY DEFERRED, "persona_id" bigint NULL REFERENCES "core_persona" ("id") DEFERRABLE INITIALLY DEFERRED, "punto_id" bigint NOT NULL REFERENCES "core_puntoacceso" ("id") DEFERRABLE INITIALLY DEFERRED, "terreno_id" bigint NOT NULL REFERENCES "core_terreno" ("id") DEFERRABLE INITIALLY DEFERRED, "nombre_invitado" varchar(120) NOT NULL, "solicitante_id" bigint NULL REFERENCES "core_persona" ("id") DEFERRABLE INITIALLY DEFERRED, "invitacion_id" bigint NULL REFERENCES "core_invitacion" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "core_invitacion" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "nombre_invitado" varchar(120) NOT NULL, "nonce" varchar(64) NOT NULL UNIQUE, "emitida_en" datetime NOT NULL, "duracion_minutos" integer unsigned NOT NULL CHECK ("duracion_minutos" >= 0), "vence_en" datetime NOT NULL, "estado" varchar(12) NOT NULL, "utilizada_en" datetime NULL, "revocada_en" datetime NULL, "punto_id" bigint NOT NULL REFERENCES "core_puntoacceso" ("id") DEFERRABLE INITIALLY DEFERRED, "revocada_por_id" integer NULL REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED, "solicitante_id" bigint NOT NULL REFERENCES "core_persona" ("id") DEFERRABLE INITIALLY DEFERRED, "terreno_id" bigint NOT NULL REFERENCES "core_terreno" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "core_participacion" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "tipo" varchar(30) NOT NULL, "creada" datetime NOT NULL, "asignada_por_id" integer NULL REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED, "persona_id" bigint NOT NULL REFERENCES "core_persona" ("id") DEFERRABLE INITIALLY DEFERRED, "vivienda_id" bigint NOT NULL REFERENCES "core_vivienda" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "participacion_unica" UNIQUE ("persona_id", "vivienda_id"));

CREATE TABLE "core_persona" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "identificador" varchar(30) NOT NULL UNIQUE, "nombre" varchar(120) NOT NULL, "email" varchar(254) NOT NULL, "usuario_id" integer NULL UNIQUE REFERENCES "auth_user" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "core_puntoacceso" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "nombre" varchar(100) NOT NULL, "activo" bool NOT NULL, "terreno_id" bigint NOT NULL REFERENCES "core_terreno" ("id") DEFERRABLE INITIALLY DEFERRED, "vivienda_id" bigint NULL REFERENCES "core_vivienda" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "core_terreno" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "nombre" varchar(100) NOT NULL, "direccion" varchar(200) NOT NULL, "administrador_id" bigint NOT NULL REFERENCES "core_persona" ("id") DEFERRABLE INITIALLY DEFERRED, "duracion_invitacion_minutos" integer unsigned NOT NULL CHECK ("duracion_invitacion_minutos" >= 0));

CREATE TABLE "core_trabajo" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "funcion" varchar(100) NOT NULL, "activo" bool NOT NULL, "persona_id" bigint NOT NULL REFERENCES "core_persona" ("id") DEFERRABLE INITIALLY DEFERRED, "terreno_id" bigint NOT NULL REFERENCES "core_terreno" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "trabajo_unico" UNIQUE ("persona_id", "terreno_id"));

CREATE TABLE "core_vivienda" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "codigo" varchar(30) NOT NULL, "tipo" varchar(15) NOT NULL, "terreno_id" bigint NOT NULL REFERENCES "core_terreno" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "vivienda_codigo_por_terreno" UNIQUE ("terreno_id", "codigo"));

CREATE INDEX "core_autorizacion_persona_id_d0c9c684" ON "core_autorizacion" ("persona_id");

CREATE INDEX "core_autorizacion_punto_id_e6c3c36b" ON "core_autorizacion" ("punto_id");

CREATE INDEX "core_cambioduracion_actor_id_7e32d7e6" ON "core_cambioduracion" ("actor_id");

CREATE INDEX "core_cambioduracion_invitacion_id_f5d5936b" ON "core_cambioduracion" ("invitacion_id");

CREATE INDEX "core_cambioduracion_terreno_id_0938193a" ON "core_cambioduracion" ("terreno_id");

CREATE INDEX "core_confirmacion_intento_id_04ee74b2" ON "core_confirmacion" ("intento_id");

CREATE INDEX "core_credencial_persona_id_dac054f4" ON "core_credencial" ("persona_id");

CREATE INDEX "core_dispositivo_punto_id_d8e83bb7" ON "core_dispositivo" ("punto_id");

CREATE INDEX "core_intent_persona_3e2ddb_idx" ON "core_intento" ("persona_id", "fecha");

CREATE INDEX "core_intent_punto_i_db7442_idx" ON "core_intento" ("punto_id", "fecha");

CREATE INDEX "core_intento_credencial_id_8adeaacb" ON "core_intento" ("credencial_id");

CREATE INDEX "core_intento_invitacion_id_c5d22518" ON "core_intento" ("invitacion_id");

CREATE INDEX "core_intento_persona_id_bc0dcdb8" ON "core_intento" ("persona_id");

CREATE INDEX "core_intento_punto_id_46dcf03d" ON "core_intento" ("punto_id");

CREATE INDEX "core_intento_solicitante_id_0782e2b0" ON "core_intento" ("solicitante_id");

CREATE INDEX "core_intento_terreno_id_21d76ed6" ON "core_intento" ("terreno_id");

CREATE INDEX "core_invitacion_punto_id_1624aab8" ON "core_invitacion" ("punto_id");

CREATE INDEX "core_invitacion_revocada_por_id_2c165cb3" ON "core_invitacion" ("revocada_por_id");

CREATE INDEX "core_invitacion_solicitante_id_370ede98" ON "core_invitacion" ("solicitante_id");

CREATE INDEX "core_invitacion_terreno_id_dc4b720b" ON "core_invitacion" ("terreno_id");

CREATE INDEX "core_participacion_asignada_por_id_01c9c062" ON "core_participacion" ("asignada_por_id");

CREATE INDEX "core_participacion_persona_id_9b87abbd" ON "core_participacion" ("persona_id");

CREATE INDEX "core_participacion_vivienda_id_85bec9dc" ON "core_participacion" ("vivienda_id");

CREATE INDEX "core_puntoacceso_terreno_id_429e8bc7" ON "core_puntoacceso" ("terreno_id");

CREATE INDEX "core_puntoacceso_vivienda_id_ef1f7918" ON "core_puntoacceso" ("vivienda_id");

CREATE INDEX "core_terreno_administrador_id_814dc886" ON "core_terreno" ("administrador_id");

CREATE INDEX "core_trabajo_persona_id_3a64169d" ON "core_trabajo" ("persona_id");

CREATE INDEX "core_trabajo_terreno_id_bd20c1ae" ON "core_trabajo" ("terreno_id");

CREATE INDEX "core_vivienda_terreno_id_bc0caf83" ON "core_vivienda" ("terreno_id");
