import unittest

loader = unittest.TestLoader()
suite = loader.loadTestsFromName('tests.test_openrouter_pipeline')
runner = unittest.TextTestRunner(verbosity=2)
result = runner.run(suite)

if not result.wasSuccessful():
    print("=== FAILURES & ERRORS ===")
    for failure in result.failures + result.errors:
        print(failure[0])
        print(failure[1])
