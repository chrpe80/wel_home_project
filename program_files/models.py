from werkzeug.security import generate_password_hash
import secrets
import string


class User:

    def __init__(self, fname: str, lname: str, email: str, role: str):
        match all([
            isinstance(fname, str),
            isinstance(lname, str),
            isinstance(email, str),
            isinstance(role, str),
        ]):
            case True:
                self._fname = fname
                self._lname = lname
                self._email = email

                match role in ("medlem", "yttre", "inre", "admin"):
                    case True:
                        self._role = role
                    case False:
                        raise ValueError("Det finns ingen roll med det namnet.")

                psw = self.generate_password()
                self._psw = psw

                hashed = self.psw_hash(psw)
                self._hashed = hashed

            case False:
                raise ValueError("Alla värden måste vara av typen str.")

    @staticmethod
    def generate_password():
        characters = f"{string.ascii_letters}{string.digits}"
        result = [secrets.choice(characters) for _ in range(16)]
        psw = "".join(result)
        return psw

    @staticmethod
    def psw_hash(password):
        return generate_password_hash(password, method='scrypt', salt_length=16)

    @property
    def fname(self):
        return self._fname

    @property
    def lname(self):
        return self._lname

    @property
    def psw(self):
        return self._psw

    @property
    def hashed(self):
        return self._hashed

    @property
    def email(self):
        return self._email

    @property
    def role(self):
        return self._role

    def to_dict(self):
        username = f"{self.fname}_{self.lname}".lower()
        return {
            "username": username,
            "fname": self.fname,
            "lname": self.lname,
            "email": self.email,
            "hashed": self.hashed,
            "role": self.role,
        }
