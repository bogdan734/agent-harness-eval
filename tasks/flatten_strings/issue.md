`flatten(['ab', ['cd']])` crashes with RecursionError. Strings must be treated as single items: the result should be ['ab', 'cd'].
