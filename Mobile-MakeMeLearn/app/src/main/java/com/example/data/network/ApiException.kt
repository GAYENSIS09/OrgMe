package com.example.data.network

/**
 * HTTP failure that keeps the status code.
 *
 * Callers use the code to tell a terminal outcome (404/409: the approval is
 * already decided or the run is over) from a transient failure worth showing
 * to the user.
 */
class ApiException(val code: Int, message: String) : Exception(message)
