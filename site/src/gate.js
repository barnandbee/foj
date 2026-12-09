// A light sign-in screen in front of the site. It keeps casual visitors out; it is not
// encryption, and anyone who knows the data file addresses can still fetch them.
// The build sets __LOGIN_HASH__ from SITE_USERNAME and SITE_PASSWORD (see vite.config.js);
// without them there is no sign-in screen.
const KEY = 'wfe-login'
const HASH = __LOGIN_HASH__
export const hasLogin = !!HASH

const stored = () => {
  try {
    return localStorage.getItem(KEY)
  } catch {
    return null
  }
}

async function digest(user, pass) {
  const text = `wfe-login:${user.trim().toLowerCase()}:${pass.trim()}`
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('')
}

export const unlocked = () => !HASH || stored() === HASH

// Shows the sign-in form in `main` and resolves once the right username and password are entered.
export function gate(main) {
  document.body.classList.add('locked')
  main.innerHTML = `<section class="band-x gate">
  <h1>Sign in</h1>
  <p class="lede">Work Futures Explorer is shared with invited readers. Enter the username and password you were given.</p>
  <form id="gate" class="gate-form">
    <label>Username <input name="user" autocomplete="username" autocapitalize="none" spellcheck="false" required></label>
    <label>Password <input name="pass" type="password" autocomplete="current-password" required></label>
    <p class="gate-err" role="alert" hidden></p>
    <button type="submit" class="btn">Sign in</button>
  </form>
  <p class="muted gate-note">This device stays signed in until you sign out at the foot of any page.</p>
</section>`
  const form = main.querySelector('#gate')
  const err = form.querySelector('.gate-err')
  form.user.focus()
  return new Promise((resolve) => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault()
      if (!crypto.subtle) {
        err.textContent = 'Sign-in needs a secure (https) connection. Open the site from its https address.'
        err.hidden = false
        return
      }
      const h = await digest(form.user.value, form.pass.value)
      if (h !== HASH) {
        err.textContent = 'That username and password don’t match. Check them and try again.'
        err.hidden = false
        form.pass.select()
        return
      }
      try {
        localStorage.setItem(KEY, h)
      } catch {
        // Private browsing can block storage: the visitor signs in again next time.
      }
      document.body.classList.remove('locked')
      resolve()
    })
  })
}

export function signOut() {
  try {
    localStorage.removeItem(KEY)
  } catch {
    // nothing stored
  }
  location.reload()
}
