export interface User {
  username: string
  /** Name and role, as decisions and scenarios show them */
  name: string
}

export interface SignInRequest {
  username: string
  password: string
}
