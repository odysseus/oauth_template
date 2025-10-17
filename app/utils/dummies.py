def user_generator(max: int = 1000):
    for n in range(max):
        yield {
            "email": f"foo{n}@example.com",
            "username": "foo{n}",
            "password": "fooP@ssword{n}123!",
        }
