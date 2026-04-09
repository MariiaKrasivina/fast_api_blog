const state = {
  token: localStorage.getItem("token") || "",
  search: "",
  currentUserId: null,
};

const $ = (id) => document.getElementById(id);

const ui = {
  registerForm: $("register-form"),
  loginForm: $("login-form"),
  postForm: $("post-form"),
  profileForm: $("profile-form"),
  profileBio: $("profile-bio"),
  profileAvatarFile: $("profile-avatar-file"),
  profileMeta: $("profile-meta"),
  profileAvatarPreview: $("profile-avatar-preview"),
  posts: $("posts"),
  tokenState: $("token-state"),
  toast: $("toast"),
  btnLoad: $("btn-load-posts"),
  btnProfile: $("btn-profile"),
  btnLogout: $("btn-logout"),
  searchForm: $("search-form"),
  searchInput: $("search-input"),
};

function showToast(text, isError = false) {
  ui.toast.textContent = text;
  ui.toast.classList.remove("hidden");
  ui.toast.style.borderColor = isError ? "#9f1c10" : "#171717";
  setTimeout(() => ui.toast.classList.add("hidden"), 2600);
}

function authHeaders() {
  return state.token ? { Authorization: `Bearer ${state.token}` } : {};
}

async function api(url, options = {}) {
  const response = await fetch(url, options);
  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const detail = payload?.detail || `HTTP ${response.status}`;
    throw new Error(detail);
  }

  return payload;
}

function setToken(token) {
  state.token = token || "";
  if (state.token) {
    localStorage.setItem("token", state.token);
  } else {
    localStorage.removeItem("token");
    state.currentUserId = null;
  }
  ui.tokenState.textContent = state.token ? "установлен" : "нет";
}

function renderPosts(posts) {
  if (!posts.length) {
    ui.posts.innerHTML = "<p>Пока пусто. Создай первый пост.</p>";
    return;
  }

  ui.posts.innerHTML = posts
    .map((post) => {
      const canEdit = state.currentUserId && Number(state.currentUserId) === Number(post.author_id);

      return `
      <article class="post">
        <h3>${escapeHtml(post.title)}</h3>
        ${isValidImageUrl(post.image_url) ? `<img class="post-image" src="${escapeHtml(post.image_url)}" alt="post image" />` : ""}
        <p>${escapeHtml(post.content)}</p>
        <div class="post-meta">
          <span>@${escapeHtml(post.author?.username || "unknown")} • ❤ ${post.likes_count}</span>
          <div class="post-actions">
            <button class="btn btn-like ${post.is_liked ? "liked" : ""}" data-like-id="${post.id}">${post.is_liked ? "Убрать лайк" : "Лайк"}</button>
            ${canEdit ? `<button class="btn" type="button" data-edit-id="${post.id}">Редактировать</button>` : ""}
            ${canEdit ? `<button class="btn btn-danger" type="button" data-delete-id="${post.id}">Удалить</button>` : ""}
          </div>
        </div>
        ${canEdit
          ? `
          <form class="post-edit-form hidden" data-edit-form-id="${post.id}">
            <input name="title" value="${escapeHtml(post.title)}" required maxlength="200" />
            <textarea name="content" rows="3" required>${escapeHtml(post.content)}</textarea>
            <input name="image" type="file" accept="image/*" />
            <div class="post-actions">
              <button class="btn btn-primary" type="button" data-save-edit-id="${post.id}">Сохранить</button>
              <button class="btn" type="button" data-cancel-edit-id="${post.id}">Отмена</button>
            </div>
          </form>
        `
          : ""}
      </article>
    `;
    })
    .join("");
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

// Принимаем только URL, которые явно указывают на файл на сервере или внешний ресурс
function isValidImageUrl(url) {
  return typeof url === "string" && (url.startsWith("/") || url.startsWith("http://") || url.startsWith("https://"));
}

async function loadPosts() {
  const params = new URLSearchParams();
  if (state.search.trim()) {
    params.set("search", state.search.trim());
  }

  const data = await api(`/api/posts?${params.toString()}`, {
    headers: {
      ...authHeaders(),
    },
  });
  renderPosts(data.posts || []);
}

async function registerUser(formData) {
  const body = {
    username: formData.get("username"),
    email: formData.get("email"),
    password: formData.get("password"),
  };

  await api("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  showToast("Пользователь создан");
  ui.registerForm.reset();
}

async function loginUser(formData) {
  const username = formData.get("username");
  const password = formData.get("password");
  const params = new URLSearchParams({ username, password });

  const tokenData = await api(`/api/auth/login?${params.toString()}`, {
    method: "POST",
  });

  setToken(tokenData.access_token);
  showToast("Вход выполнен");
  ui.loginForm.reset();
}

async function createPost(formData) {
  if (!state.token) {
    throw new Error("Сначала войди в аккаунт");
  }

  const body = {
    title: formData.get("title"),
    content: formData.get("content"),
  };

  const createdPost = await api("/api/posts", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
    },
    body: JSON.stringify(body),
  });

  const imageFile = formData.get("image");
  if (imageFile && imageFile.size > 0) {
    await uploadPostImage(createdPost.id, imageFile);
  }

  showToast("Пост опубликован");
  ui.postForm.reset();
  await loadPosts();
}

async function uploadPostImage(postId, file) {
  const payload = new FormData();
  payload.append("file", file);

  await api(`/api/posts/${postId}/image`, {
    method: "POST",
    headers: {
      ...authHeaders(),
    },
    body: payload,
  });
}

async function likePost(postId) {
  if (!state.token) {
    throw new Error("Нужна авторизация");
  }

  await api(`/api/posts/${postId}/like`, {
    method: "POST",
    headers: {
      ...authHeaders(),
    },
  });

  await loadPosts();
}

async function updatePost(postId, formData) {
  if (!state.token) {
    throw new Error("Нужна авторизация");
  }

  if (!postId || isNaN(Number(postId))) {
    throw new Error("Некорректный ID поста");
  }

  const body = {
    title: (formData.get("title") || "").toString(),
    content: (formData.get("content") || "").toString(),
  };

  await api(`/api/posts/${postId}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
    },
    body: JSON.stringify(body),
  });

  const imageFile = formData.get("image");
  if (imageFile && imageFile.size > 0) {
    await uploadPostImage(postId, imageFile);
  }

  showToast("Пост обновлен");
  await loadPosts();
}

async function deletePost(postId) {
  if (!state.token) {
    throw new Error("Нужна авторизация");
  }

  if (!postId || isNaN(Number(postId))) {
    throw new Error("Некорректный ID поста");
  }

  await api(`/api/posts/${postId}`, {
    method: "DELETE",
    headers: {
      ...authHeaders(),
    },
  });

  showToast("Пост удален");
  await loadPosts();
}

async function loadProfile(showToastMessage = true) {
  if (!state.token) {
    throw new Error("Нужна авторизация");
  }

  const me = await api("/api/users/me", {
    headers: { ...authHeaders() },
  });

  state.currentUserId = me.id;
  ui.profileBio.value = me.bio || "";
  ui.profileMeta.textContent = `@${me.username} • ${me.email}`;

  if (me.avatar_url) {
    ui.profileAvatarPreview.src = me.avatar_url;
    ui.profileAvatarPreview.classList.remove("hidden");
  }

  if (showToastMessage) {
    showToast(`Ты: ${me.username} (${me.email})`);
  }
}

async function updateProfile(formData) {
  if (!state.token) {
    throw new Error("Сначала войди в аккаунт");
  }

  const bio = (formData.get("bio") || "").toString();

  await api("/api/users/me", {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
    },
    body: JSON.stringify({ bio }),
  });

  const avatarFile = formData.get("avatar");
  if (avatarFile && avatarFile.size > 0) {
    const avatarPayload = new FormData();
    avatarPayload.append("file", avatarFile);
    await api("/api/users/me/avatar", {
      method: "POST",
      headers: {
        ...authHeaders(),
      },
      body: avatarPayload,
    });
  }

  showToast("Профиль обновлен");
  ui.profileAvatarFile.value = "";
  await loadProfile(false);
}

function wireEvents() {
  ui.registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await registerUser(new FormData(ui.registerForm));
    } catch (err) {
      showToast(err.message, true);
    }
  });

  ui.loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await loginUser(new FormData(ui.loginForm));
      await loadProfile(false);
      await loadPosts(); // loadPosts после loadProfile — чтобы кнопки "Редактировать" появились сразу
    } catch (err) {
      showToast(err.message, true);
    }
  });

  ui.postForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await createPost(new FormData(ui.postForm));
    } catch (err) {
      showToast(err.message, true);
    }
  });

  ui.profileForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await updateProfile(new FormData(ui.profileForm));
    } catch (err) {
      showToast(err.message, true);
    }
  });

  ui.posts.addEventListener("click", async (e) => {
    const likeBtn = e.target.closest("[data-like-id]");
    if (likeBtn) {
      likeBtn.disabled = true;
      try {
        await likePost(likeBtn.dataset.likeId);
      } catch (err) {
        showToast(err.message, true);
      } finally {
        likeBtn.disabled = false;
      }
      return;
    }

    const editBtn = e.target.closest("[data-edit-id]");
    if (editBtn) {
      const form = ui.posts.querySelector(`[data-edit-form-id="${editBtn.dataset.editId}"]`);
      if (form) {
        form.classList.toggle("hidden");
      }
      return;
    }

    const saveEditBtn = e.target.closest("[data-save-edit-id]");
    if (saveEditBtn) {
      const form = ui.posts.querySelector(`[data-edit-form-id="${saveEditBtn.dataset.saveEditId}"]`);
      if (!form) {
        showToast("Форма редактирования не найдена", true);
        return;
      }

      saveEditBtn.disabled = true;
      try {
        await updatePost(saveEditBtn.dataset.saveEditId, new FormData(form));
        form.classList.add("hidden");
      } catch (err) {
        showToast(err.message, true);
      } finally {
        saveEditBtn.disabled = false;
      }
      return;
    }

    const deleteBtn = e.target.closest("[data-delete-id]");
    if (deleteBtn) {
      const shouldDelete = window.confirm("Удалить этот пост?");
      if (!shouldDelete) {
        return;
      }

      deleteBtn.disabled = true;
      try {
        await deletePost(deleteBtn.dataset.deleteId);
      } catch (err) {
        showToast(err.message, true);
      } finally {
        deleteBtn.disabled = false;
      }
      return;
    }

    const cancelBtn = e.target.closest("[data-cancel-edit-id]");
    if (cancelBtn) {
      const form = ui.posts.querySelector(`[data-edit-form-id="${cancelBtn.dataset.cancelEditId}"]`);
      if (form) {
        form.classList.add("hidden");
      }
    }
  });

  ui.btnLoad.addEventListener("click", async () => {
    try {
      await loadPosts();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  ui.btnProfile.addEventListener("click", async () => {
    try {
      await loadProfile();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  ui.btnLogout.addEventListener("click", () => {
    setToken("");
    showToast("Токен очищен");
  });

  ui.searchForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    state.search = ui.searchInput.value || "";
    try {
      await loadPosts();
    } catch (err) {
      showToast(err.message, true);
    }
  });
}

async function init() {
  setToken(state.token);
  wireEvents();
  try {
    if (state.token) {
      await loadProfile(false);
    }
    await loadPosts();
  } catch (err) {
    showToast(err.message, true);
  }
}

init();
