import { describe, expect, it } from 'vitest'
import { staffEmailFormatValid } from '../app/utils/staffEmail'
import { userValidationDetail } from '../app/utils/userUpdate'

describe('Create User email and server validation', () => {
  it.each(['staff@gmail.com', 'staff+clinic@gmail.com', ' STAFF@GMAIL.COM ', 'dentist@clinic.in'])('accepts %s', email => {
    expect(staffEmailFormatValid(email)).toBe(true)
  })
  it.each(['', 'staff', 'staff@gmail', 'staff@@gmail.com', 'staff @gmail.com', 'staff..test@gmail.com', 'staff@gmail..com'])('rejects %s', email => {
    expect(staffEmailFormatValid(email)).toBe(false)
  })
  it('reports the actual field without echoing password input', () => {
    const message = userValidationDetail({ data: { detail: [{ loc: ['body', 'password'], msg: 'String should have at least 8 characters', input: 'secret' }] } })
    expect(message).toBe('password: String should have at least 8 characters')
    expect(message).not.toContain('secret')
  })
})
