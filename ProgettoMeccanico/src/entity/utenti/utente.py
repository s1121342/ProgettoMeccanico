from datetime import datetime
import hashlib
import hmac
import os


class Utente:
    """Entità base Utente, allineata al Class Diagram GestioneOperativa_2."""

    _ALGORITMO_HASH = "pbkdf2_sha256"
    _ITERAZIONI_HASH = 260_000

    def __init__(
        self,
        id_utente: int,
        nome: str,
        cognome: str,
        email: str,
        telefono: str,
        data_nascita: datetime,
        password_hash: str = "",
    ):
        self._id = id_utente
        self._nome = nome
        self._cognome = cognome
        self._email = email
        self._telefono = telefono
        self._data_nascita = data_nascita
        self._password_hash = ""
        if password_hash:
            self.password_hash = password_hash

    # --- GETTER & SETTER ---
    @property
    def id(self) -> int:
        return self._id

    @id.setter
    def id(self, value: int):
        self._id = value

    @property
    def nome(self) -> str:
        return self._nome

    @nome.setter
    def nome(self, value: str):
        self._nome = value

    @property
    def cognome(self) -> str:
        return self._cognome

    @cognome.setter
    def cognome(self, value: str):
        self._cognome = value

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str):
        self._email = value

    @property
    def telefono(self) -> str:
        return self._telefono

    @telefono.setter
    def telefono(self, value: str):
        self._telefono = value

    @property
    def data_nascita(self) -> datetime:
        return self._data_nascita

    @data_nascita.setter
    def data_nascita(self, value: datetime):
        self._data_nascita = value

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @password_hash.setter
    def password_hash(self, value: str):
        val = str(value or "").strip()
        if not val:
            self._password_hash = ""
        elif self.is_hash_valido(val):
            self._password_hash = val
        else:
            self.imposta_password(val)

    # --- METODI DI HASHING E VERIFICA ---
    @classmethod
    def is_hash_valido(cls, valore: str) -> bool:
        parti = str(valore).split("$")
        return len(parti) == 4 and parti[0] == cls._ALGORITMO_HASH

    @classmethod
    def genera_hash_password(cls, password_chiara: str) -> str:
        if not password_chiara:
            raise ValueError("La password non può essere vuota.")
        salt = os.urandom(16).hex()
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            str(password_chiara).encode("utf-8"),
            bytes.fromhex(salt),
            cls._ITERAZIONI_HASH,
        )
        return f"{cls._ALGORITMO_HASH}${cls._ITERAZIONI_HASH}${salt}${dk.hex()}"

    def imposta_password(self, password_chiara: str) -> None:
        if self.is_hash_valido(password_chiara):
            self._password_hash = password_chiara
        else:
            self._password_hash = self.genera_hash_password(password_chiara)

    def verifica_password(self, password_chiara: str) -> bool:
        if not self._password_hash or not password_chiara:
            return False

        if self.is_hash_valido(self._password_hash):
            try:
                _, iter_str, salt_hex, hash_atteso = self._password_hash.split("$")
                dk = hashlib.pbkdf2_hmac(
                    "sha256",
                    str(password_chiara).encode("utf-8"),
                    bytes.fromhex(salt_hex),
                    int(iter_str),
                )
                return hmac.compare_digest(dk.hex(), hash_atteso)
            except Exception:
                return False

        # Fallback per migrazione da eventuale valore legacy non ancora hashato
        if hmac.compare_digest(str(self._password_hash), str(password_chiara)):
            self.imposta_password(password_chiara)
            return True
        return False