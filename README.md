# OAuth2 Template App

This app contains a working authentication system with user accounts and OAuth2. It's a good template/starting point for a fully-featured application. 

## Environment Variables

A listing of the environment variables used:

* `DATABASE_URL = "sqlite:///backend.db`: The database location for the local, SQLite installation.
* `SECRET_KEY = {see below}`: Used to encrypt secure JSON Web Tokens (JWT). 
* `ALGORITHM = "HS256"`: The algorithm used to encode the JWTs. 
* `ACCESS_TOKEN_EXPIRE_MINUTES = 23040`: Specifies how long a given token will be good for. These are bearer tokens so whoever has the token can access the site. 

Generate a new cryptographic key using the following:

```sh
$ openssl rand -hex 32
```

Will give 256 bits of random information. The `Settings` class will look at `.env` and `.env.local`, it can be configured to look at more files. It then stores only the values we specify in the `Settings` class. 