-module(book_clock).
-export([microseconds/1]).
%% Time a function, in microseconds.
microseconds(Fun) -> {Micros, _} = timer:tc(Fun), Micros.
