from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from models import UserRegister, UserLogin, Post
from database import get_connection, init_db
from auth import hash_password, verify_password, create_token, get_current_user
from datetime import datetime

app = FastAPI()
init_db()

# ─────────────────────────────────────
# Helper functions
# ─────────────────────────────────────

def user_helper(row) -> dict:
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"]
        # password NOT included! 🔐
    }

def post_helper(row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "content": row["content"],
        "user_id": row["user_id"],
        "created_at": row["created_at"]
    }

# ─────────────────────────────────────
# Auth endpoints
# ─────────────────────────────────────

# POST register
@app.post("/register")
def register(user: UserRegister):
    conn = get_connection()
    cursor = conn.cursor()

    # check if username already exists
    cursor.execute("SELECT * FROM users WHERE username = ?", (user.username,))
    existing = cursor.fetchone()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    # hash password before saving!
    hashed = hash_password(user.password)

    cursor.execute(
        "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
        (user.username, user.email, hashed)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {
        "id": new_id,
        "username": user.username,
        "email": user.email,
        "message": "Account created successfully!"
    }

# POST login
@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (form_data.username,))
    db_user = cursor.fetchone()
    conn.close()
    if not db_user or not verify_password(form_data.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Wrong username or password")
    token = create_token({"sub": db_user["username"]})
    return {
        "access_token": token,
        "token_type": "bearer"
    }

# ─────────────────────────────────────
# Post endpoints
# ─────────────────────────────────────

# GET all posts — public, no token needed
@app.get("/posts")
def get_posts():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM posts")
    rows = cursor.fetchall()
    conn.close()
    return [post_helper(row) for row in rows]

# GET one post — public
@app.get("/posts/{id}")
def get_post(id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM posts WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return post_helper(row)
    raise HTTPException(status_code=404, detail="Post not found")

# POST create post — protected! 🔐
@app.post("/posts")
def create_post(post: Post, current_user = Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO posts (title, content, user_id, created_at) VALUES (?, ?, ?, ?)",
        (post.title, post.content, current_user["id"], datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {
        "id": new_id,
        "title": post.title,
        "content": post.content,
        "user_id": current_user["id"],
        "author": current_user["username"]
    }

# PUT update post — protected! 🔐
@app.put("/posts/{id}")
def update_post(id: int, post: Post, current_user = Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor()

    # check post exists and belongs to current user!
    cursor.execute("SELECT * FROM posts WHERE id = ?", (id,))
    existing = cursor.fetchone()

    if not existing:
        raise HTTPException(status_code=404, detail="Post not found")

    if existing["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not your post!")

    cursor.execute(
        "UPDATE posts SET title=?, content=? WHERE id=?",
        (post.title, post.content, id)
    )
    conn.commit()
    conn.close()
    return {"id": id, "title": post.title, "content": post.content}

# DELETE post — protected! 🔐
@app.delete("/posts/{id}")
def delete_post(id: int, current_user = Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor()

    # check post belongs to current user!
    cursor.execute("SELECT * FROM posts WHERE id = ?", (id,))
    existing = cursor.fetchone()

    if not existing:
        raise HTTPException(status_code=404, detail="Post not found")

    if existing["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not your post!")

    cursor.execute("DELETE FROM posts WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"message": "Post deleted successfully"}

# GET my posts — protected! 🔐
@app.get("/myposts")
def get_my_posts(current_user = Depends(get_current_user)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM posts WHERE user_id = ?", (current_user["id"],))
    rows = cursor.fetchall()
    conn.close()
    return [post_helper(row) for row in rows]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)