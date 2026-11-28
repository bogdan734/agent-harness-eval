`@retry(times=3)` calls the function only twice, and when every attempt fails it returns None instead of raising the last error.
