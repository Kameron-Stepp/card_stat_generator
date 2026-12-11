import { useEffect, useState } from "react"
import type { Character, Enemies } from "./helpers/typing"


export default function Enemies({character} : {character: Character}) {
    const [enemies, setEnemies] = useState<Enemies[]>([])

    useEffect(() => {
        fetch(`http://localhost:3000/${character.name}/enemies`)
        .then((res) => res.json())
        .then((data) => setEnemies(data))

    }, [character])

    return(
        <>
            {enemies.map((enemy, index) => 
                <div className="enemy" key={index}>
                    <img src={``} alt={enemy.enemy_name}></img>
                    <h2>Enemy Name: {enemy.enemy_name}</h2>
                    <h3>Death Count: {enemy.death_count}</h3>
                </div>
            )}
        </>
    )
}