import secrets
from datetime import datetime, timedelta

class CreateAndSaveTokenAndExpiry:
    def __init__(self, db, username):
        self.db = db
        self.username = username

    def get_col(self):
        col = self.db.get_collection("user")
        return col

    def get_user(self, col):
        user = col.find_one({"username": self.username})
        return user

    @staticmethod
    def user_exist(user):
        return bool(user)

    @staticmethod
    def generate_token():
        token = secrets.token_urlsafe(16)
        return token

    @staticmethod
    def calculate_token_expiry():
        expiry = datetime.now() + timedelta(minutes=30)
        return expiry

    def save_token_and_expiry_in_db(self, col, token, expiry):
        query_filter = {'username': self.username}
        operation = {'$set': {"token": token, "token_expiry": expiry}}
        col.update_one(query_filter, operation)

    def run(self):
        col = self.get_col()
        user = self.get_user(col)
        token = self.generate_token()
        expiry = self.calculate_token_expiry()
        if self.user_exist(user):
            self.save_token_and_expiry_in_db(col, token, expiry)
            return token, user
        else:
            raise LookupError


